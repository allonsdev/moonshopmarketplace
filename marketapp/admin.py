from django.contrib import admin
from .models import *


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ('shop_name', 'user', 'approved', 'status', 'created_at', 'updated_at')
    list_filter = ('approved', 'status')
    search_fields = ('shop_name', 'user__username', 'user__email')

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'is_available', 'new', 'created')
    list_filter = ('is_available', 'new', 'category')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'category__name')

@admin.register(Variation)
class VariationAdmin(admin.ModelAdmin):
    list_display = ('product', 'variation_category', 'variation_value', 'is_active')
    list_filter = ('variation_category', 'is_active')
    search_fields = ('product__name', 'variation_value')

@admin.register(ReviewRating)
class ReviewRatingAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'status', 'created_at')
    list_filter = ('status', 'rating')
    search_fields = ('product__name', 'user__username', 'user__email')

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('cart_id', 'create')

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'quantity', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('product__name', 'user__username')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_id', 'user', 'amount_paid', 'payment_method', 'status', 'created_at')
    list_filter = ('payment_method', 'status')
    search_fields = ('payment_id', 'user__username', 'user__email')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'user', 'order_total', 'status', 'created_at')
    list_filter = ('status', 'is_ordered')
    search_fields = ('order_number', 'user__username', 'user__email')

@admin.register(OrderProduct)
class OrderProductAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'product_price', 'ordered')
    list_filter = ('ordered',)
    search_fields = ('order__order_number', 'product__name', 'user__username')
    
@admin.register(SiteVisit)
class SiteVisitAdmin(admin.ModelAdmin):
    list_display = ('ip_address', 'user', 'timestamp')
    list_filter = ('timestamp',)
    search_fields = ('ip_address', 'user__username')

@admin.register(LogTrail)
class LogTrailAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'timestamp')
    list_filter = ('timestamp', 'action')
    search_fields = ('user__username', 'action')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'city', 'state', 'country')
    search_fields = ('user__username', 'city', 'state', 'country')

@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    list_display = ('subject', 'created_at', 'sent', 'sent_at')
    list_filter = ('sent', 'created_at', 'sent_at')
    search_fields = ('subject', 'message')

@admin.register(Blog)
class BlogAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'published_on', 'status')
    list_filter = ('status', 'published_on')
    search_fields = ('title', 'author__username')

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'added_on')
    search_fields = ('user__username', 'product__name')


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('product', 'customer', 'quantity', 'total_price', 'payment_status', 'sale_date')
    list_filter = ('payment_status', 'sale_date')
    search_fields = ('product__name', 'customer__username')
    date_hierarchy = 'sale_date'


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'first_name', 'surname', 'phone_number', 'email', 'status', 'created_at', 'updated_at')
    search_fields = ('user__username', 'first_name', 'surname', 'phone_number', 'email')
    list_filter = ('status', 'created_at', 'updated_at')
    ordering = ('-created_at',)

@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ('file', 'newsletter')


@admin.register(PaynowPayment)
class PaynowPaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'status', 'paid', 'created', 'updated')
    search_fields = ('user__username', 'reference', 'paynow_reference')
    list_filter = ('status', 'paid', 'created')

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('user', 'balance')  # Display in the admin panel
    search_fields = ('user__username',)  # Allow searching by username
    list_filter = ('balance',)  # Filter by balance