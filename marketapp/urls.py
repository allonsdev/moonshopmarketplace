from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),  # Example home route
    path('shop/', views.shop, name='shop'),
    path('cart/', views.cart, name='cart'),
    path('services/', views.services, name='services'),
    path('payments/', views.payments, name='payments'),
    path('confirmation/', views.confirmation, name='confirmation'),
    path('status/', views.status, name='status'),
    path('contact/', views.contact, name='contact'),
    path('account/', views.account, name='account'),
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('remove-cart-item/', views.remove_cart_item, name='remove_cart_item'),
     
    #Vendor URLs
    path('vendor/application/', views.vendor_application, name='vendor_application'),
    path('vendor/create-product/', views.create_product, name='create_product'),
    path('vendor/update-product/', views.update_product, name='update_product'),
    path('vendor/remove-product/<int:product_id>/', views.remove_product, name='remove_product'),
    path('vendor/manage-emailing-list/', views.manage_emailing_list, name='manage_emailing_list'),
    path('vendor/manageproducts/', views.manageproducts, name='manageproducts'),
    path('vendor/profit-loss-analytics/', views.profit_loss_analytics, name='profit_loss_analytics'),
    path('vendor/profile/', views.vendorprofile, name='vendorprofile'),
    path('vendor/transactions/', views.transactions, name='vendor_transactions'),
    path('vendor/dashboard/', views.vendordashboard,name='vendordashboard'),
    path('vendor/salesandorders/', views.salesandorders,name='salesandorders'),
    path('place-order/', views.place_order, name='place_order'),
    
    
    
    path('vendor/approve/<int:id>/', views.approve_vendor, name='approve_vendor'),
    path('vendor/decline/<int:id>/', views.decline_vendor, name='decline_vendor'),
    path('vendor/disable/<int:id>/', views.disable_vendor, name='disable_vendor'),
    path('vendor/enable/<int:id>/', views.enable_vendor, name='enable_vendor'),
    path('product/approve/<int:product_id>/', views.approve_product, name='approve_product'),
    path('product/decline/<int:product_id>/', views.decline_product, name='decline_product'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('update-cart-item/', views.update_cart_item, name='update_cart_item'),
    
    path('paynow_return/<int:payment_id>/', views.paynow_return, name="paynow_return"),
    path('paynow_update/<int:order_id>/', views.paynow_update, name="paynow_update"),
    
    
    
    # Admin URLs
    path('admins/approve-decline-vendor/', views.approve_decline_vendor, name='approve_decline_vendor'),
    path('admins/view-transactions/', views.view_transactions, name='admin_transactions'),
    path('admins/view-activity-report/', views.view_activity_report, name='activity_report'),
    path('admins/approve-decline-product/', views.approve_decline_product, name='approve_decline_product'),
    path('admins/view-feedbacks/', views.view_feedbacks, name='feedbacks'),
    path('admins/dashboard/', views.dashboard, name='dashboard'),
    path('admins/newsletter/', views.newsletter, name='newsletter'),
    path('admins/managevendors/', views.managevendors, name='managevendors'),
    path('admins/managetranscations/', views.managetranscations, name='managetranscations'),
    path('admins/manageproductsandsales/', views.managesalesandproducts, name='manageproductsandsales'),
]
