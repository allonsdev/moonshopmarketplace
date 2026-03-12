from django.shortcuts import render,get_object_or_404
from .models import *
from django.contrib.auth.models import *
from django.contrib import messages
from django.shortcuts import redirect
from django.contrib.auth import authenticate, login  as LoginAuth ,logout
from django.shortcuts import render
from django.db.models import Sum, Avg, Count, F
from django.utils.timezone import now
from datetime import timedelta
from django.views.decorators.csrf import csrf_exempt
from django.contrib.admin.models import LogEntry
from django.db.models.functions import TruncWeek, TruncMonth
from threading import Thread  
from django.http import HttpResponse
from django.core.mail import EmailMessage
from django.conf import settings
from concurrent.futures import ThreadPoolExecutor
from django.core.paginator import Paginator
from django.utils import timezone
from decimal import Decimal
from django.utils.crypto import get_random_string
import json
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from .models import CartItem
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import time

from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.contrib import messages
from django.conf import settings
from django.utils import timezone

# Import Paynow class
from paynow import Paynow
from .models import PaynowPayment

def generate_transaction_id():
    """
    Generates a unique id which will be used by paynow to refer to the payment
    initiated
    """
    return str(int(time.time() * 1000))

def paynow_payment(request):
    """
    This is the functions that initiates the payment process. This is
    where the magic starts
    """
    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            cleaned_data = form.cleaned_data

            # Generate unique Transaction ID
            transaction_id = generate_transaction_id()

            # Generate Urls to pass to Paynow. These are generated dynamicaly
            # and should be absolute
            # result url is used by paynow system to update yo website on the status of a payment
            r = reverse('payments:paynow_update', args=(transaction_id, ))
            result_url = request.build_absolute_uri(r)
            # return url is the url paynow will return the payee to your site
            r = reverse('payments:paynow_return', args=(transaction_id,))
            return_url = request.build_absolute_uri(r)


            # Create an instance of the Paynow class optionally setting the result and return url(s)
            paynow = Paynow(settings.PAYNOW_INTEGRATION_ID,
                            settings.PAYNOW_INTEGRATION_KEY,
                            result_url,
                            return_url,
                            )

            # Create a new payment passing in the reference for that payment(e.g invoice id, or anything that you can
            # use to identify the transaction and the user's email address.
            payment = paynow.create_payment(transaction_id, form.cleaned_data['email'])


            # You can then start adding items to the payment python passing in the name of the item and the price of the
            # item. This is useful when the site has a shopping cart
            payment.add(form.cleaned_data['details'], form.cleaned_data['amount'])

            # When you are finally ready to send your payment to Paynow, you can use the `send` method
            # in the `paynow` object and save the response from paynow in a variable
            response = paynow.send(payment)

            if response.success:
                # Get the link to redirect the user to, then use it as you see fit
                redirect_url = response.redirect_url

                # Get the poll url (used to check the status of a transaction). You might want to save this in your DB
                poll_url = response.poll_url

                # save transaction details to database, and record as unpaid
                payment = PaynowPayment(user=request.user,
                                        status=response.status,
                                        reference=transaction_id,
                                        amount=cleaned_data['amount'],
                                        details=form.cleaned_data['details'],
                                        email=form.cleaned_data['email'],
                                        cellphone=cleaned_data['cellphone'],
                                        init_status=response.status,
                                        poll_url=poll_url,
                                        browser_url=redirect_url,
                                        )
                payment.save()
                # redirect browser to paynow site for payment
                return redirect(response.redirect_url, permanent=True)
            else:
                msg = 'Error in processing payment. Please try again'
                messages.error(request, msg)
    else:
        form = PaymentForm()
    # if not POST request or error in inputs return input form
    return render(request, 'payments/paynow_payment.html', {'form': form})

def paynow_return(request, payment_id):
    """This the point where Paynow returns user to our site"""
    # Get payment object
    payment = get_object_or_404(PaynowPayment, reference=payment_id)
    # Init Paynow oject. The urls can now be blank
    paynow = Paynow(settings.PAYNOW_INTEGRATION_ID, settings.PAYNOW_INTEGRATION_KEY, '', '')

    # Check the status of the payment with the paynow server
    payment_result = paynow.check_transaction_status(payment.poll_url)

    save_changes = False

    # check if status has changed
    if payment.status != payment_result.status:
        payment.status = payment_result.status
        save_changes = True

    # Check if paynow reference has changed
    if payment.paynow_reference != payment_result.paynow_reference:
        payment.paynow_reference = payment_result.paynow_reference
        save_changes = True

    # Check if payment is now paid
    print(payment_result.paid)
    if payment_result.paid:
        if not payment.paid:
            payment.paid = True
            payment.confirmed_at = timezone.now()

    if save_changes:
        payment.save()

    msg = "Payment for Transaction " + payment.reference + ' confirmed'
    msg += " Paynow Reference: " + payment.paynow_reference
    messages.success(request, msg)
    msg = "Paynow Payment status => " + payment.status
    messages.success(request, msg)




    return redirect(reverse('index'))


def paynow_update(request, payment_reference):
    """This the point which Paynow polls our site with a payment status. I find it best to check with the Paynow Server.
     I also do the check when a payer is returned to the site when user is returned to site"""

    # Get saved paymend details
    payment = get_object_or_404(PaynowPayment, reference=payment_reference)
    # Init paynow object. The URLS can be blank
    paynow = Paynow(settings.PAYNOW_INTEGRATION_ID, settings.PAYNOW_INTEGRATION_KEY, '', '')
    # Check the status of the payment with paynow server
    payment_result = paynow.check_transaction_status(payment.poll_url)

    save_changes = False

    # check if status has changed
    if payment.status != payment_result.status:
        payment.status = payment_result.status
        save_changes = True

    # Check if paynow reference has changed
    if payment.paynow_reference != payment_result.paynow_reference:
        payment.paynow_reference = payment_result.paynow_reference
        save_changes = True

    # Check if payment is now paid
    if payment_result.paid:
        if not payment.paid:
            payment.paid = True
            payment.confirmed_at = timezone.now()

    if save_changes:
        payment.save()

    return HttpResponse('ok')




def send_bulk_emails(newsletter, recipients,attachments):
    emails = []
    for recipient in recipients:
        email = EmailMessage(
            subject=newsletter.subject,
            body=f"{newsletter.header}\n\n{newsletter.message}",
            from_email=settings.DEFAULT_FROM_EMAIL,  # Get "from email" from settings
            to=[recipient]
        )
        print('This is is awesome')
        for attachment in attachments:
            print(attachment)
            email.attach_file(attachment.file.path)
            
        emails.append(email)

    # Use ThreadPoolExecutor to send emails asynchronously
    with ThreadPoolExecutor(max_workers=10) as executor:
        executor.map(lambda email: email.send(), emails)

@login_required
def add_funds(request):
    """API to add money to wallet"""
    if request.method == 'POST':
        amount = float(request.POST.get('amount', 0))
        if amount > 0:
            wallet, created = Wallet.objects.get_or_create(user=request.user)
            wallet.add_funds(amount)
            return JsonResponse({"message": "Funds added successfully!", "new_balance": wallet.balance})
    return JsonResponse({"error": "Invalid request"}, status=400)

@login_required
def use_funds(request):
    """API to deduct money from wallet"""
    if request.method == 'POST':
        amount = float(request.POST.get('amount', 0))
        wallet = get_object_or_404(Wallet, user=request.user)
        if wallet.deduct_funds(amount):
            return JsonResponse({"message": "Payment successful!", "remaining_balance": wallet.balance})
        return JsonResponse({"error": "Insufficient balance"}, status=400)

def send_email_async(email):
    email.send()

@login_required
def add_to_cart(request, product_id):
    # Retrieve the product
  # Retrieve the product
    product = get_object_or_404(Product, id=product_id)

    # Get or create the user's cart, assuming the cart is identified by the user's session or user
    cart, created = Cart.objects.get_or_create(cart_id=request.session.session_key, create__date=timezone.now().date())

    # Check if the cart item already exists for the user and product
    cart_item = CartItem.objects.filter(cart=cart, product=product, user=request.user, is_active=True).first()

    if cart_item:
        # If the product already exists in the cart, increment its quantity
        cart_item.quantity += 1
        cart_item.save()
    else:
        # Otherwise, create a new CartItem for the product
        CartItem.objects.create(cart=cart, product=product, user=request.user, quantity=1, is_active=True)

    # Redirect the user back to the shopping page or cart page
    return redirect('shop')  # You can change this to
@login_required
def place_order(request):
    comm = Decimal(0.09)
    if request.method == 'POST':
        # Extract billing details
        first_name = request.POST['first_name']
        last_name = request.POST['last_name']
        phone = request.POST['phone']
        email = request.POST['email']
        address = request.POST['address']
        country = request.POST.get('country', 'Not provided')
        state = request.POST['state']
        city = request.POST['city']
        order_note = request.POST.get('order_note', '')
        payment_method = request.POST['payment_method']

        # Get cart items
        cart_items = CartItem.objects.filter(user=request.user)
        if not cart_items.exists():
            return redirect('cart')

        # Calculate order total
        order_total = sum(item.product.price * item.quantity for item in cart_items)
        tax = order_total * Decimal(0.18)  # Example tax rate
        final_total = order_total + tax

        # Create Order
        order = Order.objects.create(
            user=request.user,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            email=email,
            address=address,
            country=country,
            state=state,
            city=city,
            order_note=order_note,
            order_total=final_total,
            tax=tax,
            order_number=get_random_string(10).upper(),
        )

        # Save Order Products and Sales Entries
        for item in cart_items:
            # Save Order Product
            order_product = OrderProduct.objects.create(
                order=order,
                user=request.user,
                product=item.product,
                quantity=item.quantity,
                product_price=item.product.price,
            )
            # Save Sale Entry
            Sale.objects.create(
    customer=request.user,
    product=item.product,
    quantity=item.quantity,
    total_price=item.quantity * item.product.price,
    commission=(item.quantity * item.product.price) * comm,  # Deduct 9% commission
    payment_status=payment_method != 'cod',  # Payment confirmed if not COD
)


        # Clear cart
        cart_items.update(is_active=False)

        # Handle Payment
        if payment_method == 'paypal':
            order.status = 'Accepted'
            order.is_ordered = True
            order.save()
            transaction_id = generate_transaction_id()
            r = reverse('paynow_update', args=(transaction_id, ))
            result_url = request.build_absolute_uri(r)
            # return url is the url paynow will return the payee to your site
            r = reverse('paynow_return', args=(transaction_id,))
            return_url = request.build_absolute_uri(r)
            paynow = Paynow(settings.PAYNOW_INTEGRATION_ID,
                            settings.PAYNOW_INTEGRATION_KEY,
                            result_url,
                            return_url,
                            )
            payment = paynow.create_payment(transaction_id, email)
            payment.add(order_note, final_total)
            response = paynow.send(payment)
            print(response)
            if response.success:
                redirect_url = response.redirect_url
                poll_url = response.poll_url
                payment = PaynowPayment(user=request.user,
                                        status=response.status,
                                        reference=transaction_id,
                                        amount=final_total,
                                        details= order_note,
                                        email=email,
                                        cellphone=phone,
                                        init_status=response.status,
                                        poll_url=poll_url,
                                        browser_url=redirect_url,
                                        )
                payment.save()
                return redirect("https://www.paynow.co.zw/Payment/BillPaymentLink/?q=aWQ9MjAyMjImYW1vdW50PTAuMDAmYW1vdW50X3F1YW50aXR5PTAuMDAmbD0w")
            else:
                redirect_url = response.redirect_url
                poll_url = response.poll_url
                payment = PaynowPayment(user=request.user,
                                        status=response.status,
                                        reference=transaction_id,
                                        amount=final_total,
                                        details= order_note,
                                        email=email,
                                        cellphone=phone,
                                        init_status=response.status,
                                        poll_url=poll_url,
                                        browser_url=redirect_url,
                                        )
                payment.save()
                return redirect("https://www.paynow.co.zw/Payment/BillPaymentLink/?q=aWQ9MjAyMjImYW1vdW50PTAuMDAmYW1vdW50X3F1YW50aXR5PTAuMDAmbD0w")

        elif payment_method == 'direct_bank':
            order.status = 'Accepted'
            order.is_ordered = True
            order.save()
            return redirect('shop')
        else:  # COD
            order.status = 'Accepted'
            order.is_ordered = True
            order.save()
            return redirect('shop')

    return redirect('checkout')

@login_required
def newsletter(request):
    newsletters = Newsletter.objects.all()
    
    if request.method == "POST":
        # Extract form data
        subject = request.POST.get('subject')
        header = request.POST.get('header', '')
        message = request.POST.get('message')
        send_to_vendors = request.POST.get('send_to_vendors') == 'on'
        send_to_customers = request.POST.get('send_to_customers') == 'on'
        attachment = request.FILES.get('attachment')


        # Save the newsletter
        newsletter = Newsletter.objects.create(
            subject=subject,
            header=header,
            message=message,
            send_to_vendors=send_to_vendors,
            send_to_customers=send_to_customers
        )
       
              
        # Save attachments
        if request.FILES.getlist('attachment'):
            for file in request.FILES.getlist('attachment'):
                Attachment.objects.create(newsletter=newsletter, file=file) 
        
        attachments = Attachment.objects.filter(newsletter=newsletter)
        recipients = []

        # If sending to vendors
        if send_to_vendors:
            vendors = Vendor.objects.all()  # Fetch all vendors without filtering by active status
            for vendor in vendors:
                user = vendor.user  # Assuming Vendor model has a user foreign key relation
                if user and user.username:  # Check if user exists and has a valid username (email)
                    recipients.append(user.username)

        # If sending to customers
        if send_to_customers:
            customers = CustomerProfile.objects.all()  # Fetch all customers without filtering by active status
            for customer in customers:
                user = customer.user  # Assuming Customer model has a user foreign key relation
                if user and user.username:  # Check if user exists and has a valid username (email)
                    recipients.append(user.username)

        # Remove duplicates by converting the list to a set and back to a list
        recipients = list(set(recipients))
        
        print(recipients)
        for attachment in attachments:
            print(f"Attachment ID: {attachment.id}, File Path: {attachment.file.path}, File Name: {attachment.file.name}")
        # Start sending emails asynchronously in a separate thread
        thread = Thread(target=send_bulk_emails, args=(newsletter, recipients,attachments))
        thread.start()


        return render(request, 'dashboard/newsletter.html',{'newsletters': newsletters})

    return render(request, 'dashboard/newsletter.html',{'newsletters': newsletters})

def home(request):
    # Get the latest products to display on the home page
    products = Product.objects.filter(is_available=True, approved=True).order_by('-date_joined_for_format')[:8]
    return render(request, 'shop/index.html', {'products': products})

def shop(request):
    query = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    min_price = request.GET.get('min_price', 0)
    max_price = request.GET.get('max_price', 1000000)

    # Filter products based on query and filters
    products_list = Product.objects.filter(name__icontains=query, price__gte=min_price, price__lte=max_price ,approved = True)
    if category_filter:
        products_list = products_list.filter(category__name=category_filter)

    paginator = Paginator(products_list, 8)  # Show 8 products per page
    page_number = request.GET.get('page')
    products = paginator.get_page(page_number)

    # Fetch all categories for the filter section
    categories = Category.objects.all()
    cart = Cart.objects.filter(user=request.user).first()
    
    # Get the cart items for the user's active cart
    if cart:
        cart_items = CartItem.objects.filter(cart=cart)
    else:
        cart_items = []  # If no cart exists for the user, an empty list
    
    # Calculate total
    total_price = sum(item.sub_total() for item in cart_items)
    context = {
        'products': products,
        'categories': categories,
        'query': query,
        'selected_category': category_filter,
        'min_price': min_price,
        'max_price': max_price,
        'cart_items': cart_items, 
        'total_price': total_price,
    }
 
        
    return render(request, 'shop/shop.html', context)

def logout_view(request):
    logout(request)
    return redirect('/')

@login_required
def product_filter_view(request):
    # Retrieve filter parameters from request
    search_query = request.GET.get('search', '')
    min_price = request.GET.get('min_price')    
    max_price = request.GET.get('max_price')
    color = request.GET.get('color')
    size = request.GET.get('size')
    category = request.GET.get('category')

    # Build query
    filters = Q()
    if search_query:
        filters &= Q(name__icontains=search_query) | Q(description__icontains=search_query)
    if min_price:
        filters &= Q(price__gte=min_price)
    if max_price:
        filters &= Q(price__lte=max_price)
    if color:
        filters &= Q(color=color)
    if size:
        filters &= Q(size=size)
    if category:
        filters &= Q(category=category)

    # Fetch products
    products = Product.objects.filter(filters).distinct()

    # Serialize and return JSON response
    product_data = [
        {
            'id': product.id,
            'name': product.name,
            'price': product.price,
            'color': product.color,
            'size': product.size,
            'category': product.category,
        }
        for product in products
    ]
    return JsonResponse({'products': product_data})
@login_required
def managevendors(request):
    # Fetch data for customers and vendors separately
    customers = CustomerProfile.objects.all()
    vendors = Vendor.objects.all()

    # Pass both datasets to the template
    return render(request, 'dashboard/managevendors.html', {
        'customers': customers,
        'vendors': vendors
    })
    
@login_required   
def managetranscations(request):
    orders = Order.objects.select_related('payment').all()
    return render(request, 'dashboard/managetranscations.html', {'orders': orders})


def approve_product(request, product_id):
    if request.method == "POST":
        product = get_object_or_404(Product, id=product_id)
        product.approved = True
        product.save()
        return JsonResponse({"status": "success", "message": "Product approved."})
    return JsonResponse({"status": "error", "message": "Invalid request."})

def decline_product(request, product_id):
    if request.method == "POST":
        product = get_object_or_404(Product, id=product_id)
        product.approved = False
        product.save()
        return JsonResponse({"status": "success", "message": "Product declined."})
    return JsonResponse({"status": "error", "message": "Invalid request."})
@login_required
def managesalesandproducts(request):
    sales = Sale.objects.select_related('customer', 'product').all()
    products = Product.objects.all()
    
    return render(request, 'dashboard/manageproductsandsales.html', {'sales': sales,'products':products})

def approve_vendor(request, id):
    vendor = Vendor.objects.get(id=id)
    vendor.status = "Approved"
    vendor.approved = True
    vendor.save()
    return JsonResponse({"success": True})

def decline_vendor(request, id):
    vendor = Vendor.objects.get(id=id)
    vendor.status = "Rejected"
    vendor.approved = False
    vendor.save()
    return JsonResponse({"success": True})

def disable_vendor(request, id):
    vendor = Vendor.objects.get(id=id)
    vendor.status = "Disabled"
    vendor.save()
    return JsonResponse({"success": True})

def enable_vendor(request, id):
    vendor = Vendor.objects.get(id=id)
    vendor.status = "Enabled"
    vendor.save()
    return JsonResponse({"success": True})


def remove_cart_item(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        cart_item_id = data.get('cart_item_id')

        # Get the cart item and remove it
        cart_item = get_object_or_404(CartItem, id=cart_item_id)
        cart_item.delete()

        # Calculate the new total for the cart
        cart_total = sum(item.sub_total() for item in cart_item.cart.cartitem_set.all())

        return JsonResponse({
            'success': True,
            'new_total': cart_total
        })
@login_required
def cart(request):
    cart_items = CartItem.objects.filter(user=request.user, is_active=True)
    total_price = sum(item.sub_total() for item in cart_items)  # Calculate total price
    if request.method == 'POST':
        # Create a new order
        order = Order.objects.create(user=request.user, total=sum(item.sub_total() for item in cart_items))
        for item in cart_items:
            # Add cart items to the order
            order.items.add(item)
            item.is_active = False  # Mark cart items as inactive
            item.save()
        return redirect('payment_page')  # Redirect to payment page
    
    return render(request, 'shop/cart.html', {'cart_items': cart_items, 'total_price': total_price})







@login_required
def services(request):
    return render(request, 'shop/wishlist.html')

@login_required
def payments(request):
    if request.user.is_authenticated:
        # Get the user's active cart items
        cart_items = CartItem.objects.filter(user=request.user, is_active=True)
    else:
        # Get cart items for a session-based cart
        cart = Cart.objects.get(cart_id=_get_cart_id(request))  # Replace _get_cart_id with your function
        cart_items = CartItem.objects.filter(cart=cart, is_active=True)

    # Calculate the subtotal
    subtotal = sum(item.sub_total() for item in cart_items)

    # Example shipping cost (modify as needed)
    
    shipping_cost = Decimal('4.0')
    total = subtotal + shipping_cost

    return render(request, 'shop/checkout.html', {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'shipping_cost': shipping_cost,
        'total': total
    })

@login_required
def confirmation(request):
    return render(request, 'shop/tracking.html')
@login_required
def status(request):
    return render(request, 'shop/tracking.html')

@login_required
def contact(request):
    return render(request, 'shop/contact.html')

@login_required
def account(request):
    # Get the logged-in user's profile
    customer_profile = CustomerProfile.objects.filter(user=request.user).first()
    
    # Get orders related to the logged-in user
    user_orders = Order.objects.filter(user=request.user, is_ordered=True).prefetch_related('itemproducts')
    if request.method == "POST":
        # Get or create the CustomerProfile for the logged-in user
        customer_profile, created = CustomerProfile.objects.get_or_create(user=request.user)

        # Update profile fields from the POST data
        customer_profile.first_name = request.POST.get("first_name", customer_profile.first_name)
        customer_profile.surname = request.POST.get("surname", customer_profile.surname)
        customer_profile.phone_number = request.POST.get("phone_number", customer_profile.phone_number)
        customer_profile.address = request.POST.get("address", customer_profile.address)
        customer_profile.email = request.POST.get("email", customer_profile.email)
        customer_profile.save()

        return render(request, 'dashboard/customerprofile.html', {
        'customer_profile': customer_profile,
        'user_orders': user_orders
    })



    return render(request, 'dashboard/customerprofile.html', {
        'customer_profile': customer_profile,
        'user_orders': user_orders
    })



@csrf_exempt
def login(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        # Validate input
        if not email or not password:
            messages.error(request, 'Both email and password are required.')
            return redirect('login')
        
        # Authenticate user
        user = authenticate(request, username=email, password=password)
        if user is not None:
            if user.is_active:
                LoginAuth(request, user)
                
                # Redirect based on user group
                if user.is_superuser:
                    return redirect('dashboard')  # Redirect to Admin dashboard
                elif user.groups.filter(name='Vendor').exists():
                    try:
            # Check if the vendor exists in the Vendor model
                        vendor = Vendor.objects.get(user=user)
                        return redirect('vendordashboard')  # Redirect to Vendor dashboard
                    except Vendor.DoesNotExist:
                        return redirect('vendorprofile') 
                elif user.groups.filter(name='Shopper').exists():
                    return redirect('shop')  # Redirect to Store or Wishlist
                else:
                    messages.error(request, 'User group not recognized.')
                    return redirect('login')
            else:
                messages.error(request, 'Your account is inactive.')
                return redirect('login')
        else:
            messages.error(request, 'Invalid email or password.')
            return redirect('login')
    
    return render(request, 'dashboard/login.html')


def register(request):
    if request.method == 'POST':
        email = request.POST.get('signup-email')
        password = request.POST.get('signup-password')
        confirm_password = request.POST.get('signup-password-confirm')
        user_role = request.POST.get('user-role')

        # Validation
        if not email or not password or not confirm_password or not user_role:
            messages.error(request, 'All fields are required.')
            return redirect('register')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return redirect('register')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email is already in use.')
            return redirect('register')

        # Create user
        user = User.objects.create(
            username=email,  # Using email as the username
            email=email,
            password=make_password(password)  # Hashing the password
        )

        # Assign user to the selected group
        try:
            group = Group.objects.get(name=user_role)
            user.groups.add(group)
        except Group.DoesNotExist:
            messages.error(request, f'The group "{user_role}" does not exist.')
            return redirect('register')

        user.save()
        messages.success(request, 'Account created successfully. You can now log in.')
        return redirect('login')

    return render(request, 'dashboard/register.html')



@login_required
def create_newsletter(request):
    if request.method == "POST":
        # Extract form data
        subject = request.POST.get('subject')
        header = request.POST.get('header', '')
        message = request.POST.get('message')
        send_to_vendors = request.POST.get('send_to_vendors') == 'on'
        send_to_customers = request.POST.get('send_to_customers') == 'on'

        # Save the newsletter
        newsletter = Newsletter.objects.create(
            subject=subject,
            header=header,
            message=message,
            send_to_vendors=send_to_vendors,
            send_to_customers=send_to_customers
        )

        # Save attachments
        if request.FILES.getlist('attachments'):
            for file in request.FILES.getlist('attachments'):
                Attachment.objects.create(newsletter=newsletter, file=file)

        # Send the newsletter
        send_newsletter(newsletter.id)

        return HttpResponse("Newsletter sent successfully!")

    return render(request, 'newsletter/create_newsletter.html')


# Vendor Views
@login_required
def vendordashboard(request):
    # Get all payments and their count
    
    loggedvendor = Vendor.objects.get(user=User.objects.get(username=request.user))
    Payment.objects.filter(date__year=now().year,orderproduct__product__vendor=loggedvendor)
    all_payments = Payment.objects.filter(orderproduct__product__vendor=loggedvendor)
    payment_count = all_payments.count()
    last_5_payments = all_payments.order_by('-date')[:5]

    # Get total sales count and total sales value
    total_sales_count = Sale.objects.filter(product__vendor=loggedvendor).count()
    total_sales_value = Sale.objects.filter(product__vendor=loggedvendor).aggregate(total_value=Sum('total_price'))['total_value'] or 0

    # Calculate profit
    product_cost = Product.objects.filter(vendor=loggedvendor).aggregate(total_cost=Sum(F('price') * F('stock')))['total_cost'] or 0
    profit = total_sales_value - product_cost

    # Get average customer satisfaction as a percentage
    avg_satisfaction = ReviewRating.objects.aggregate(average_rating=Avg('rating'))['average_rating'] or 0
    avg_satisfaction_percentage = avg_satisfaction * 20  # Assuming a 5-star rating system

    # Get total payments by month
    payments_by_month = (
        Payment.objects.filter(date__year=now().year,orderproduct__product__vendor=loggedvendor)
        .annotate(month=F('date__month'))
        .values('month')
        .annotate(total_payments=Sum('amount_paid'))
        .order_by('month')
    )

    # Get sales, revenue, and profit by month
    sales_data_by_month = (
        Sale.objects.filter(sale_date__year=now().year,product__vendor=loggedvendor)
        .annotate(month=F('sale_date__month'))
        .values('month')
        .annotate(
            sales_count=Count('id'),
            revenue=Sum('total_price'),
            profit=Sum('total_price') - Sum(F('product__price') * F('quantity'))
        )
        .order_by('month')
    )

    # Get last 5 orders
    last_5_orders = Sale.objects.filter(product__vendor=loggedvendor).order_by('-sale_date')[:5]

    # Get visits data by date
    visits_by_date = SiteVisit.objects.values('timestamp').annotate(visit_count=Count('id')).order_by('timestamp')
    recent_orders = OrderProduct.objects.filter(product__vendor = loggedvendor,ordered=True).order_by('-created_at')[:5]
    total_sales_value = Sale.objects.aggregate(total_sales=Sum('total_price'))['total_sales']
    # Get visits count by user and by date
    visits_by_user = SiteVisit.objects.values('user').annotate(visit_count=Count('id')).order_by('-visit_count')
    remaining_product_value = 0

# Loop over each product to calculate the remaining value
    for product in Product.objects.filter(vendor=loggedvendor):
        sold_quantity = Sale.objects.filter(product=product).aggregate(total_sold=Sum('quantity'))['total_sold'] or 0
        remaining_quantity = product.stock - sold_quantity
        remaining_value = remaining_quantity * product.price
        remaining_product_value += remaining_value
        

    # Pass data to the template
    context = {
        'payment_count': payment_count,
        'last_5_payments': last_5_payments,
        'total_sales_count': total_sales_count,
        'profit': profit,
        'avg_satisfaction_percentage': avg_satisfaction_percentage,
        'payments_by_month': payments_by_month,
        'sales_data_by_month': sales_data_by_month,
        'last_5_orders': last_5_orders,
        'visits_by_date': visits_by_date,
        'visits_by_user': visits_by_user,
        'recent_orders': recent_orders,
        'total_sales_value': total_sales_value,
        'remaining_product_value': remaining_product_value,
    }

    return render(request, 'dashboard/index8.html', context)
@login_required
def vendor_application(request):
    return render(request, 'vendor_application.html')




def update_cart_item(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        cart_item_id = data.get('cart_item_id')
        new_quantity = data.get('quantity')

        # Get the cart item and update its quantity
        cart_item = get_object_or_404(CartItem, id=cart_item_id)
        cart_item.quantity = new_quantity
        cart_item.save()

        # Calculate new subtotal for the cart item
        new_subtotal = cart_item.sub_total()

        # Calculate the new total for the cart
        cart_total = sum(item.sub_total() for item in cart_item.cart.cartitem_set.all())

        return JsonResponse({
            'success': True,
            'new_subtotal': new_subtotal,
            'new_total': cart_total
        })


def create_product(request):
    return render(request, 'create_product.html')



@csrf_exempt  # Use this only if not using the csrf_token in the request headers
def update_product(request):
    if request.method == 'POST':
        product_id = request.POST.get('id')
        name = request.POST.get('name')
        price = request.POST.get('price')
        stock = request.POST.get('stock')
        description = request.POST.get('description')
        image = request.FILES.get('image')  # Optional if updating the image

        product = get_object_or_404(Product, id=product_id)
        product.name = name
        product.price = price
        product.stock = stock
        product.description = description
        
        if image:
            product.image = image

        try:
            product.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
        return redirect('manageproducts') 



def update_vendor_status(request, vendor_id):
    if request.method == "POST":
        # Retrieve vendor instance
        vendor = get_object_or_404(Vendor, id=vendor_id)

        # Extract status and approved values from request
        new_status = request.POST.get("status")
        is_approved = request.POST.get("approved") == "true"

        # Update the vendor object
        vendor.status = new_status
        vendor.approved = is_approved
        vendor.save()

        # Respond with success message
        return JsonResponse({
            "message": "Vendor status updated successfully!",
            "status": vendor.status,
            "approved": vendor.approved,
        })
    else:
        return JsonResponse({"error": "Invalid request method"}, status=400)
    
    
    
    
       
def remove_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        product.delete()
        return redirect('manageproducts')  # Replace 'product_list' with your product listing view name
    
@login_required
def manage_emailing_list(request):
    return render(request, 'manage_emailing_list.html')


@login_required
def manageproducts(request):
    
    current_vendor = Vendor.objects.get(user=User.objects.get(username=request.user))  # Get the current logged-in user
    categories = Category.objects.all()
    products = Product.objects.filter(vendor = current_vendor).all()
    productcount = products.count()
    
    total_value = Product.objects.filter(vendor=current_vendor).aggregate(
        total_value=Sum(F('price') * F('stock'))
    )['total_value'] or 0  # Default to 0 if no products are found

    if request.method == 'POST':
        category_id = request.POST.get('category')
        name = request.POST.get('name')
        slug = request.POST.get('slug')
        description = request.POST.get('description')
        price = request.POST.get('price')
        discount = request.POST.get('discount')
        vendor = Vendor.objects.get(user=User.objects.get(username=request.POST.get('vendor')))
        print(vendor)
        approved = False
        stock = request.POST.get('stock')
        image = request.FILES.get('image')
        is_new = request.POST.get('new') == 'on'
        is_available = request.POST.get('is_available') == 'on'

        # Create Product instance
        category = Category.objects.get(id=category_id) if category_id else None

        product = Product.objects.create(
            category=category,
            name=name,
            slug=slug,
            description=description,
            price=price,
            discount=discount,
            vendor=vendor,
            approved=approved,
            stock=stock,
            image=image,
            new=is_new,
            is_available=is_available
        )
        product.save()
    context = {
        'categories': categories,
        'products': products,
        'productcount': productcount,
        'total_value': total_value,
    }
    return render(request, 'dashboard/manageproducts.html',context)
@login_required
def profit_loss_analytics(request):
    return render(request, 'profit_loss_analytics.html')


@login_required
def vendorprofile(request):
    if request.method == "POST":
        shop_name = request.POST.get('shop_name')
        phone_number = request.POST.get('phone_number')
        first_name = request.POST.get('first_name')
        surname = request.POST.get('last_name')
        address = request.POST.get('address')
        website = request.POST.get('website')

        # Check if a vendor profile already exists for the user
        if Vendor.objects.filter(user=request.user).exists():
            vendor = Vendor.objects.get(user=request.user)
            vendor.shop_name = shop_name
            vendor.phone_number = phone_number
            vendor.first_name = first_name
            vendor.surname = surname
            vendor.address = address
            vendor.website = website
            vendor.save()
            messages.success(request, "Vendor profile updated successfully!")
        else:
            Vendor.objects.create(
                user=request.user,
                shop_name=shop_name,
                phone_number=phone_number,
                first_name=first_name,
                surname=surname,
                address=address,
                website=website,
            )
            messages.success(request, "Vendor profile created successfully!")

        return redirect('vendorprofile')

    # Fetch vendor data if exists
    vendor = Vendor.objects.filter(user=request.user).first()
    return render(request, 'dashboard/vendorprofile.html', {'vendor': vendor})

@login_required
def customer_profile(request):
    if request.method == "POST":
        first_name = request.POST.get('first_name')
        surname = request.POST.get('surname')
        phone_number = request.POST.get('phone_number')
        address = request.POST.get('address')
        email = request.POST.get('email')

        # Check if a customer profile already exists for the user
        if CustomerProfile.objects.filter(user=request.user).exists():
            customer = CustomerProfile.objects.get(user=request.user)
            customer.first_name = first_name
            customer.surname = surname
            customer.phone_number = phone_number
            customer.address = address
            customer.email = email
            customer.save()
            messages.success(request, "Customer profile updated successfully!")
        else:
            CustomerProfile.objects.create(
                user=request.user,
                first_name=first_name,
                surname=surname,
                phone_number=phone_number,
                address=address,
                email=email,
            )
            messages.success(request, "Customer profile created successfully!")

        return redirect('customer_profile')

    # Fetch customer data if exists
    customer = CustomerProfile.objects.filter(user=request.user).first()
    return render(request, 'dashboard/customer_profile.html', {'customer': customer})


@login_required
def salesandorders(request):
    current_vendor = Vendor.objects.get(user=User.objects.get(username=request.user))  # Get the current logged-in user

    orders = Order.objects.filter(itemproducts__product__vendor=current_vendor).all()
    sales = Sale.objects.select_related('customer', 'product').filter(product__vendor= current_vendor).all()  # Fetch all sales with related customer and product
 
    context = {
        'orders': orders,
        'sales': sales,
    }
    return render(request, 'dashboard/salesandorders.html', context)

    
@login_required  
def transactions(request):
        # Fetching all orders with their related order products
    current_vendor = Vendor.objects.get(user=User.objects.get(username=request.user))  # Get the current logged-in user

    orders = Order.objects.filter(itemproducts__product__vendor=current_vendor).prefetch_related('itemproducts').all()
    context = {
        'orders': orders
    }
    
    return render(request, 'dashboard/transcations.html',context)


@login_required
def dashboard(request):
       # Total Sales
    total_sales = Sale.objects.count()
    total_vendors  = Vendor.objects.count()
    # Total Earnings
    total_earnings = Payment.objects.aggregate(total=Sum('amount_paid'))['total'] or 0

    # Total Products
    total_products = Product.objects.count()

    # Top Products
    top_products = Product.objects.annotate(order_count=Count('orderproduct')).order_by('-order_count')[:5]
    top_products = Product.objects.annotate(order_count=Count('orderproduct')).order_by('-order_count')[:5]

    # Get all category names
    categories = Category.objects.values_list('name', flat=True)

    # Prepare data for Chartist
    product_names = [product.name for product in top_products]  # Labels (x-axis)
    series_data = []

    # Create series for each category dynamically
    for category in categories:
        category_data = [
            product.order_count if product.category.name == category else 0
            for product in top_products
        ]
        series_data.append(category_data)

    # Sales by Week
    sales_by_week = (
        Sale.objects.annotate(week=TruncWeek('sale_date'))
        .values('week')
        .annotate(total=Count('id'))
        .order_by('week')
    )

    # Sales by Month
    sales_by_month = (
        Sale.objects.annotate(month=TruncMonth('sale_date'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )
    
    weekly_data = {"labels": [entry["week"].strftime("%Y-%W") for entry in sales_by_week], "data": [entry["total"] for entry in sales_by_week]}
    monthly_data = {"labels": [entry["month"].strftime("%Y-%m") for entry in sales_by_month], "data": [entry["total"] for entry in sales_by_month]}

    # Top Vendors
    top_vendors = Vendor.objects.annotate(product_count=Count('products')).order_by('-product_count')[:10]

    # Log Trail
    log_trail = LogEntry.objects.select_related('user').all().order_by('-action_time')[:5]
    
    print(top_vendors)
    
    context = {
        'total_sales': total_sales,
        'total_earnings': total_earnings,
        'total_products': total_products,
        'top_products': top_products,
        'sales_by_week': sales_by_week,
        'sales_by_month': sales_by_month,
        'top_vendors': top_vendors,
        'log_trail': log_trail,
        'total_vendors': total_vendors,
        'weekly_data': weekly_data,
        'monthly_data': monthly_data,
        'series_data': series_data,
        'categories': list(categories),
        'product_names': product_names,
        
    }
    return render(request, 'dashboard/index.html',context)

def approve_decline_vendor(request):
    return render(request, 'approve_decline_vendor.html')

def view_transactions(request):
    return render(request, 'admin_transactions.html')

def view_activity_report(request):
    return render(request, 'activity_report.html')

def approve_decline_product(request):
    return render(request, 'approve_decline_product.html')

def view_feedbacks(request):
    return render(request, 'feedbacks.html')




def blog_home(request):
    return render(request, 'blog_home.html')

def blog_post(request):
    return render(request, 'blog_post.html')

def create_blog_post(request):
    return render(request, 'create_blog_post.html')

def update_blog_post(request):
    return render(request, 'update_blog_post.html')

def delete_blog_post(request):
    return render(request, 'delete_blog_post.html')

def blog_categories(request):
    return render(request, 'blog_categories.html')

def blog_archive(request):
    return render(request, 'blog_archive.html')