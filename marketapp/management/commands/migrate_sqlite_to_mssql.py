import sqlite3
from django.core.management.base import BaseCommand
from django.db import connections
from django.core.management import call_command
import pandas as pd


class Command(BaseCommand):
    help = "Drop all tables in MSSQL and recreate them from Django migrations"

    def handle(self, *args, **options):
        mssql_conn = connections['default']

        print("Disabling constraints and dropping all tables in SQL Server...")
        with mssql_conn.cursor() as cursor:
            cursor.execute("""
                DECLARE @tableName NVARCHAR(256);
                DECLARE @constraintName NVARCHAR(256);
                DECLARE @sql NVARCHAR(MAX);

                -- Disable all foreign key constraints
                DECLARE constraint_cursor CURSOR FOR
                SELECT TABLE_NAME, CONSTRAINT_NAME
                FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
                WHERE CONSTRAINT_TYPE = 'FOREIGN KEY';

                OPEN constraint_cursor;
                FETCH NEXT FROM constraint_cursor INTO @tableName, @constraintName;

                WHILE @@FETCH_STATUS = 0
                BEGIN
                    SET @sql = 'ALTER TABLE ' + QUOTENAME(@tableName) + ' DROP CONSTRAINT ' + QUOTENAME(@constraintName);
                    EXEC sp_executesql @sql;
                    
                    FETCH NEXT FROM constraint_cursor INTO @tableName, @constraintName;
                END

                CLOSE constraint_cursor;
                DEALLOCATE constraint_cursor;

                -- Drop all tables
                DECLARE table_cursor CURSOR FOR 
                SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE';

                OPEN table_cursor;
                FETCH NEXT FROM table_cursor INTO @tableName;

                WHILE @@FETCH_STATUS = 0
                BEGIN
                    SET @sql = 'DROP TABLE ' + QUOTENAME(@tableName);
                    EXEC sp_executesql @sql;

                    FETCH NEXT FROM table_cursor INTO @tableName;
                END

                CLOSE table_cursor;
                DEALLOCATE table_cursor;
            """)

        print("All tables dropped successfully.")

        # Step 2: Run Django migrations
        print("Running Django migrations to recreate schema...")
        call_command("migrate")
        print("Migrations applied successfully!")

        # Step 3: Optional - Migrate data from SQLite
        migrate_data = input("Do you want to migrate data from SQLite? (yes/no): ").strip().lower()
        if migrate_data == "yes":
            self.migrate_data_from_sqlite()
        else:
            print("Skipping data migration.")

    def migrate_data_from_sqlite(self):
        print("Migrating data from SQLite to SQL Server...")
        sqlite_conn = sqlite3.connect("db.sqlite3")
        sqlite_cursor = sqlite_conn.cursor()
        mssql_conn = connections['default']

        # Get tables from SQLite
        sqlite_cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [table[0] for table in sqlite_cursor.fetchall() if table[0] != "sqlite_sequence"]

        for table_name in tables:
            print(f"Migrating data for table: {table_name}")

            df = pd.read_sql_query(f"SELECT * FROM {table_name}", sqlite_conn)

            # Get column names from SQL Server
            with mssql_conn.cursor() as cursor:
                cursor.execute(f"SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table_name}'")
                mssql_columns = [row[0] for row in cursor.fetchall()]

            insert_columns = [col for col in df.columns if col in mssql_columns]

            # Check if the table has an identity column
            with mssql_conn.cursor() as cursor:
                cursor.execute(f"""
                    SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_NAME = '{table_name}' AND COLUMNPROPERTY(object_id(TABLE_NAME), COLUMN_NAME, 'IsIdentity') = 1
                """)
                identity_column = cursor.fetchone()

            if identity_column:
                identity_column = identity_column[0]
                print(f"  -> Enabling IDENTITY_INSERT for {table_name}")

                with mssql_conn.cursor() as cursor:
                    cursor.execute(f"SET IDENTITY_INSERT {table_name} ON")

            # Insert data
            for _, row in df.iterrows():
                values = [f"'{str(val)}'" if val is not None else "NULL" for val in row[insert_columns].values]
                columns_str = ", ".join(insert_columns)
                values_str = ", ".join(values)

                sql = f"INSERT INTO {table_name} ({columns_str}) VALUES ({values_str})"

                with mssql_conn.cursor() as cursor:
                    try:
                        cursor.execute(sql)
                    except Exception as e:
                        print(f"Error inserting into {table_name}: {e}")

            if identity_column:
                print(f"  -> Disabling IDENTITY_INSERT for {table_name}")
                with mssql_conn.cursor() as cursor:
                    cursor.execute(f"SET IDENTITY_INSERT {table_name} OFF")

            mssql_conn.commit()

        print("Data migration completed successfully!")
        sqlite_conn.close()
