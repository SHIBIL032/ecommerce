from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from .models import Category, Product, ProductImage, UserProfile, Size, Color
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncDate
from datetime import timedelta, datetime
from django.utils import timezone
import json
import calendar
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from .models import Order, OrderItem, Coupon, Offer
from django.utils import timezone


User = get_user_model()



@csrf_protect
@never_cache
def admin_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None and user.is_staff:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid credentials or not authorized')
    
    return render(request, 'adminpanel/login.html')


@csrf_protect
@never_cache
@login_required
def admin_logout(request):
    logout(request)
    return redirect('admin_login')


@login_required
def dashboard(request):
    # Get selected month (default to current month)
    selected_month = request.GET.get('month', timezone.now().strftime('%Y-%m'))
    year, month = map(int, selected_month.split('-'))
    
    # Calculate date ranges based on selected month
    first_day = datetime(year, month, 1).date()
    last_day = datetime(year, month, calendar.monthrange(year, month)[1]).date()
    
    # Today's date for comparisons
    today = timezone.now().date()
    yesterday = today - timedelta(days=1)
    
    # === TOTAL USERS ===
    total_users = User.objects.filter(is_staff=False).count()
    users_yesterday = User.objects.filter(
        is_staff=False,
        date_joined__date=yesterday
    ).count()
    users_day_before = User.objects.filter(
        is_staff=False,
        date_joined__date=yesterday - timedelta(days=1)
    ).count()
    
    if users_day_before > 0:
        user_change = ((users_yesterday - users_day_before) / users_day_before) * 100
    else:
        user_change = 100 if users_yesterday > 0 else 0
    
    # === TOTAL ORDERS ===
    total_orders = Order.objects.count()
    last_week_start = today - timedelta(days=7)
    last_week_end = today - timedelta(days=1)
    prev_week_start = today - timedelta(days=14)
    prev_week_end = today - timedelta(days=8)
    
    orders_last_week = Order.objects.filter(
        created_at__date__gte=last_week_start,
        created_at__date__lte=last_week_end
    ).count()
    orders_prev_week = Order.objects.filter(
        created_at__date__gte=prev_week_start,
        created_at__date__lte=prev_week_end
    ).count()
    
    if orders_prev_week > 0:
        order_change = ((orders_last_week - orders_prev_week) / orders_prev_week) * 100
    else:
        order_change = 100 if orders_last_week > 0 else 0
    
    # === TOTAL SALES (for selected month) ===
    total_revenue = Order.objects.filter(
        payment_status='completed'
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Sales for selected month
    month_sales = Order.objects.filter(
        payment_status='completed',
        created_at__date__gte=first_day,
        created_at__date__lte=last_day
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    sales_yesterday = Order.objects.filter(
        payment_status='completed',
        created_at__date=yesterday
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    sales_day_before = Order.objects.filter(
        payment_status='completed',
        created_at__date=yesterday - timedelta(days=1)
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    if sales_day_before > 0:
        sales_change = ((sales_yesterday - sales_day_before) / sales_day_before) * 100
    else:
        sales_change = 100 if sales_yesterday > 0 else 0
    
    # === PENDING ORDERS ===
    pending_orders = Order.objects.filter(status='pending').count()
    pending_yesterday = Order.objects.filter(
        status='pending',
        created_at__date=yesterday
    ).count()
    pending_day_before = Order.objects.filter(
        status='pending',
        created_at__date=yesterday - timedelta(days=1)
    ).count()
    
    if pending_day_before > 0:
        pending_change = ((pending_yesterday - pending_day_before) / pending_day_before) * 100
    else:
        pending_change = 100 if pending_yesterday > 0 else 0
    
    # === CHART DATA - For selected month ===
    daily_sales = Order.objects.filter(
        created_at__date__gte=first_day,
        created_at__date__lte=last_day,
        payment_status='completed'
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        total=Sum('total_amount'),
        count=Count('id')
    ).order_by('date')
    
    sales_dates = []
    sales_amounts = []
    for sale in daily_sales:
        sales_dates.append(sale['date'].strftime('%b %d'))
        sales_amounts.append(float(sale['total']))
    
    # Order status distribution
    order_status_data = Order.objects.values('status').annotate(
        count=Count('id')
    ).order_by('-count')
    
    status_labels = [item['status'].capitalize() for item in order_status_data]
    status_counts = [item['count'] for item in order_status_data]
    
    # Top selling products
    top_products = OrderItem.objects.values(
        'product__name'
    ).annotate(
        total_quantity=Sum('quantity'),
        total_revenue=Sum('subtotal')
    ).order_by('-total_quantity')[:5]
    
    # Category sales distribution
    category_sales = OrderItem.objects.filter(
        order__payment_status='completed'
    ).values(
        'product__category__name'
    ).annotate(
        total_revenue=Sum('subtotal')
    ).order_by('-total_revenue')[:5]
    
    category_labels = [item['product__category__name'] for item in category_sales if item['product__category__name']]
    category_revenues = [float(item['total_revenue']) for item in category_sales if item['product__category__name']]
    
    # Recent orders
    recent_orders = Order.objects.all().select_related('user').order_by('-created_at')[:5]
    
    # Active coupons and offers
    active_coupons = Coupon.objects.filter(
        is_active=True,
        is_deleted=False,
        valid_from__lte=timezone.now(),
        valid_to__gte=timezone.now()
    ).count()
    
    active_offers = Offer.objects.filter(
        is_active=True,
        is_deleted=False,
        valid_from__lte=timezone.now(),
        valid_to__gte=timezone.now()
    ).count()
    
    # Other stats
    total_categories = Category.objects.filter(is_deleted=False).count()
    total_products = Product.objects.filter(is_deleted=False).count()
    
    # Generate month options for dropdown (last 12 months)
    month_options = []
    for i in range(12):
        date = timezone.now() - timedelta(days=30*i)
        month_options.append({
            'value': date.strftime('%Y-%m'),
            'label': date.strftime('%B %Y')
        })
    
    context = {
        'total_users': total_users,
        'user_change': round(user_change, 1),
        'user_change_direction': 'up' if user_change >= 0 else 'down',
        
        'total_orders': total_orders,
        'order_change': round(order_change, 1),
        'order_change_direction': 'up' if order_change >= 0 else 'down',
        
        'total_revenue': total_revenue,
        'month_sales': month_sales,
        'sales_change': round(sales_change, 1),
        'sales_change_direction': 'up' if sales_change >= 0 else 'down',
        
        'pending_orders': pending_orders,
        'pending_change': round(pending_change, 1),
        'pending_change_direction': 'up' if pending_change >= 0 else 'down',
        
        'total_categories': total_categories,
        'total_products': total_products,
        'active_coupons': active_coupons,
        'active_offers': active_offers,
        
        'sales_dates': json.dumps(sales_dates),
        'sales_amounts': json.dumps(sales_amounts),
        'status_labels': json.dumps(status_labels),
        'status_counts': json.dumps(status_counts),
        'category_labels': json.dumps(category_labels),
        'category_revenues': json.dumps(category_revenues),
        'top_products': top_products,
        'recent_orders': recent_orders,
        
        'selected_month': selected_month,
        'month_options': month_options,
    }
    return render(request, 'adminpanel/dashboard.html', context)


@login_required
def user_list(request):
    search_query = request.GET.get('search', '')
    
    users = User.objects.filter(is_staff=False).select_related('userprofile')
    
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    users = users.order_by('-date_joined')
    
    # Pagination
    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    return render(request, 'adminpanel/user_list.html', context)


@login_required
def toggle_user_block(request, user_id):
    if request.method == 'POST':
        user = get_object_or_404(User, id=user_id, is_staff=False)
        profile, created = UserProfile.objects.get_or_create(user=user)
        
        profile.is_blocked = not profile.is_blocked
        profile.save()
        
        status = "blocked" if profile.is_blocked else "unblocked"
        messages.success(request, f'User {user.username} has been {status}')
    
    return redirect('user_list')

@login_required
def category_list(request):
    search_query = request.GET.get('search', '')
    
    categories = Category.objects.filter(is_deleted=False)
    
    if search_query:
        categories = categories.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    categories = categories.order_by('-created_at')
    
    paginator = Paginator(categories, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    return render(request, 'adminpanel/category_list.html', context)


@login_required
def category_add(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        
        Category.objects.create(name=name, description=description)
        messages.success(request, 'Category added successfully')
        return redirect('category_list')
    
    return render(request, 'adminpanel/category_form.html')


@login_required
def category_edit(request, category_id):
    category = get_object_or_404(Category, id=category_id, is_deleted=False)
    
    if request.method == 'POST':
        category.name = request.POST.get('name')
        category.description = request.POST.get('description', '')
        category.save()
        messages.success(request, 'Category updated successfully')
        return redirect('category_list')
    
    return render(request, 'adminpanel/category_form.html', {'category': category})


@login_required
def category_delete(request, category_id):
    if request.method == 'POST':
        category = get_object_or_404(Category, id=category_id)
        category.is_deleted = True
        category.save()
        messages.success(request, 'Category deleted successfully')
    
    return redirect('category_list')

@login_required
def product_list(request):
    search_query = request.GET.get('search', '')
    
    products = Product.objects.filter(is_deleted=False).select_related('category')
    
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )
    
    products = products.order_by('-created_at')
    
    paginator = Paginator(products, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    return render(request, 'adminpanel/product_list.html', context)


@login_required
def product_add(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        price = request.POST.get('price')
        category_id = request.POST.get('category')
        stock = request.POST.get('stock', 0)
        images = request.FILES.getlist('images')


        # Get selected sizes and colors
        size_ids = request.POST.getlist('sizes')
        color_ids = request.POST.getlist('colors')
        
        if len(images) < 3:
            messages.error(request, 'Please upload at least 3 images')
            categories = Category.objects.filter(is_deleted=False)
            sizes = Size.objects.all()
            colors = Color.objects.all()
            return render(request, 'adminpanel/product_form.html', {
                'categories': categories,
                'sizes': sizes,
                'colors': colors
            })
        
        category = get_object_or_404(Category, id=category_id, is_deleted=False)
        product = Product.objects.create(
            name=name,
            description=description,
            price=price,
            category=category,
            stock=stock
        )

        if size_ids:
            product.sizes.set(size_ids)
        if color_ids:
            product.colors.set(color_ids)
        
        for image in images:
            ProductImage.objects.create(product=product, image=image)
        
        messages.success(request, 'Product added successfully')
        return redirect('product_list')
    
    categories = Category.objects.filter(is_deleted=False)
    sizes = Size.objects.all()
    colors = Color.objects.all()
    return render(request, 'adminpanel/product_form.html', {
        'categories': categories,
        'sizes': sizes,
        'colors': colors
    })


@login_required
def product_edit(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_deleted=False)
    
    if request.method == 'POST':
        product.name = request.POST.get('name')
        product.description = request.POST.get('description')
        product.price = request.POST.get('price')
        product.stock = request.POST.get('stock', 0)
        category_id = request.POST.get('category')
        product.category = get_object_or_404(Category, id=category_id, is_deleted=False)

         # Update sizes and colors
        size_ids = request.POST.getlist('sizes')
        color_ids = request.POST.getlist('colors')
        product.sizes.set(size_ids)
        product.colors.set(color_ids)
        
        images = request.FILES.getlist('images')
        if images:

            if len(images) < 3:
                messages.error(request, 'Please upload at least 3 images')
                categories = Category.objects.filter(is_deleted=False)
                sizes = Size.objects.all()
                colors = Color.objects.all()
                return render(request, 'adminpanel/product_form.html', {
                    'product': product,
                    'categories': categories,
                    'sizes': sizes,
                    'colors': colors
                })
            # Delete old images
            product.images.all().delete()

            for image in images:
                ProductImage.objects.create(product=product, image=image)

        product.save()
        messages.success(request, 'Product updated successfully')
        return redirect('product_list')        
            
    
    
    categories = Category.objects.filter(is_deleted=False)
    sizes = Size.objects.all()
    colors = Color.objects.all()
    
    return render(request, 'adminpanel/product_form.html', {
        'product': product,
        'categories': categories,
        'sizes': sizes,
        'colors': colors
    })


@login_required
def product_delete(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        product.is_deleted = True
        product.save()
        messages.success(request, 'Product deleted successfully')
    
    return redirect('product_list')


@login_required
def order_list(request):
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    orders = Order.objects.all().select_related('user').prefetch_related('items')
    
    if search_query:
        orders = orders.filter(
            Q(order_number__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query)
        )
    
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    orders = orders.order_by('-created_at')
    
    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'status_choices': Order.STATUS_CHOICES,
    }
    return render(request, 'adminpanel/order_list.html', context)


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        tracking_number = request.POST.get('tracking_number', '')
        
        order.status = new_status
        if tracking_number:
            order.tracking_number = tracking_number
        order.save()
        
        messages.success(request, 'Order updated successfully')
        return redirect('order_detail', order_id=order_id)
    
    context = {
        'order': order,
        'status_choices': Order.STATUS_CHOICES,
    }
    return render(request, 'adminpanel/order_detail.html', context)


# ============ COUPON MANAGEMENT ============
@login_required
def coupon_list(request):
    search_query = request.GET.get('search', '')
    
    coupons = Coupon.objects.filter(is_deleted=False)
    
    if search_query:
        coupons = coupons.filter(Q(code__icontains=search_query))
    
    coupons = coupons.order_by('-created_at')
    
    paginator = Paginator(coupons, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    return render(request, 'adminpanel/coupon_list.html', context)


@login_required
def coupon_add(request):
    if request.method == 'POST':
        code = request.POST.get('code').upper()
        discount_type = request.POST.get('discount_type')
        discount_value = request.POST.get('discount_value')
        min_purchase_amount = request.POST.get('min_purchase_amount', 0)
        max_discount_amount = request.POST.get('max_discount_amount') or None
        usage_limit = request.POST.get('usage_limit', 1)
        valid_from = request.POST.get('valid_from')
        valid_to = request.POST.get('valid_to')
        is_active = request.POST.get('is_active') == 'on'
        
        # Check if coupon code already exists
        if Coupon.objects.filter(code=code, is_deleted=False).exists():
            messages.error(request, 'Coupon code already exists')
            return redirect('coupon_add')
        
        Coupon.objects.create(
            code=code,
            discount_type=discount_type,
            discount_value=discount_value,
            min_purchase_amount=min_purchase_amount,
            max_discount_amount=max_discount_amount,
            usage_limit=usage_limit,
            valid_from=valid_from,
            valid_to=valid_to,
            is_active=is_active,
        )
        messages.success(request, 'Coupon created successfully')
        return redirect('coupon_list')
    
    return render(request, 'adminpanel/coupon_form.html')


@login_required
def coupon_edit(request, coupon_id):
    coupon = get_object_or_404(Coupon, id=coupon_id, is_deleted=False)
    
    if request.method == 'POST':
        coupon.code = request.POST.get('code').upper()
        coupon.discount_type = request.POST.get('discount_type')
        coupon.discount_value = request.POST.get('discount_value')
        coupon.min_purchase_amount = request.POST.get('min_purchase_amount', 0)
        coupon.max_discount_amount = request.POST.get('max_discount_amount') or None
        coupon.usage_limit = request.POST.get('usage_limit', 1)
        coupon.valid_from = request.POST.get('valid_from')
        coupon.valid_to = request.POST.get('valid_to')
        coupon.is_active = request.POST.get('is_active') == 'on'
        coupon.save()
        
        messages.success(request, 'Coupon updated successfully')
        return redirect('coupon_list')
    
    return render(request, 'adminpanel/coupon_form.html', {'coupon': coupon})


@login_required
def coupon_delete(request, coupon_id):
    if request.method == 'POST':
        coupon = get_object_or_404(Coupon, id=coupon_id)
        coupon.is_deleted = True
        coupon.save()
        messages.success(request, 'Coupon deleted successfully')
    
    return redirect('coupon_list')


@login_required
def coupon_toggle_active(request, coupon_id):
    if request.method == 'POST':
        coupon = get_object_or_404(Coupon, id=coupon_id, is_deleted=False)
        coupon.is_active = not coupon.is_active
        coupon.save()
        status = "activated" if coupon.is_active else "deactivated"
        messages.success(request, f'Coupon {status} successfully')
    
    return redirect('coupon_list')


# ============ OFFER MANAGEMENT ============
@login_required
def offer_list(request):
    search_query = request.GET.get('search', '')
    
    offers = Offer.objects.filter(is_deleted=False).select_related('product', 'category')
    
    if search_query:
        offers = offers.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    offers = offers.order_by('-created_at')
    
    paginator = Paginator(offers, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    return render(request, 'adminpanel/offer_list.html', context)


@login_required
def offer_add(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        offer_type = request.POST.get('offer_type')
        discount_percentage = request.POST.get('discount_percentage')
        valid_from = request.POST.get('valid_from')
        valid_to = request.POST.get('valid_to')
        is_active = request.POST.get('is_active') == 'on'
        
        offer = Offer.objects.create(
            title=title,
            description=description,
            offer_type=offer_type,
            discount_percentage=discount_percentage,
            valid_from=valid_from,
            valid_to=valid_to,
            is_active=is_active,
        )
        
        # Set product or category based on offer type
        if offer_type == 'product':
            product_id = request.POST.get('product')
            if product_id:
                offer.product_id = product_id
        elif offer_type == 'category':
            category_id = request.POST.get('category')
            if category_id:
                offer.category_id = category_id
        elif offer_type == 'buy_x_get_y':
            offer.buy_quantity = request.POST.get('buy_quantity', 1)
            offer.get_quantity = request.POST.get('get_quantity', 1)
            product_id = request.POST.get('product')
            if product_id:
                offer.product_id = product_id
        
        offer.save()
        messages.success(request, 'Offer created successfully')
        return redirect('offer_list')
    
    products = Product.objects.filter(is_deleted=False)
    categories = Category.objects.filter(is_deleted=False)
    
    return render(request, 'adminpanel/offer_form.html', {
        'products': products,
        'categories': categories,
    })


@login_required
def offer_edit(request, offer_id):
    offer = get_object_or_404(Offer, id=offer_id, is_deleted=False)
    
    if request.method == 'POST':
        offer.title = request.POST.get('title')
        offer.description = request.POST.get('description')
        offer.offer_type = request.POST.get('offer_type')
        offer.discount_percentage = request.POST.get('discount_percentage')
        offer.valid_from = request.POST.get('valid_from')
        offer.valid_to = request.POST.get('valid_to')
        offer.is_active = request.POST.get('is_active') == 'on'
        
        # Reset related fields
        offer.product = None
        offer.category = None
        offer.buy_quantity = None
        offer.get_quantity = None
        
        # Set based on offer type
        if offer.offer_type == 'product':
            product_id = request.POST.get('product')
            if product_id:
                offer.product_id = product_id
        elif offer.offer_type == 'category':
            category_id = request.POST.get('category')
            if category_id:
                offer.category_id = category_id
        elif offer.offer_type == 'buy_x_get_y':
            offer.buy_quantity = request.POST.get('buy_quantity', 1)
            offer.get_quantity = request.POST.get('get_quantity', 1)
            product_id = request.POST.get('product')
            if product_id:
                offer.product_id = product_id
        
        offer.save()
        messages.success(request, 'Offer updated successfully')
        return redirect('offer_list')
    
    products = Product.objects.filter(is_deleted=False)
    categories = Category.objects.filter(is_deleted=False)
    
    return render(request, 'adminpanel/offer_form.html', {
        'offer': offer,
        'products': products,
        'categories': categories,
    })


@login_required
def offer_delete(request, offer_id):
    if request.method == 'POST':
        offer = get_object_or_404(Offer, id=offer_id)
        offer.is_deleted = True
        offer.save()
        messages.success(request, 'Offer deleted successfully')
    
    return redirect('offer_list')


@login_required
def offer_toggle_active(request, offer_id):
    if request.method == 'POST':
        offer = get_object_or_404(Offer, id=offer_id, is_deleted=False)
        offer.is_active = not offer.is_active
        offer.save()
        status = "activated" if offer.is_active else "deactivated"
        messages.success(request, f'Offer {status} successfully')
    
    return redirect('offer_list')