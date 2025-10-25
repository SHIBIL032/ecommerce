from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model
from .models import Category, Product, ProductImage, UserProfile
from django.db.models import Q


User = get_user_model()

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


@login_required
def admin_logout(request):
    logout(request)
    return redirect('admin_login')


@login_required
def dashboard(request):
    total_users = User.objects.filter(is_staff=False).count()
    total_categories = Category.objects.filter(is_deleted=False).count()
    total_products = Product.objects.filter(is_deleted=False).count()
    
    context = {
        'total_users': total_users,
        'total_categories': total_categories,
        'total_products': total_products,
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
        images = request.FILES.getlist('images')
        
        if len(images) < 3:
            messages.error(request, 'Please upload at least 3 images')
            return redirect('product_add')
        
        category = get_object_or_404(Category, id=category_id)
        product = Product.objects.create(
            name=name,
            description=description,
            price=price,
            category=category
        )
        
        for image in images:
            ProductImage.objects.create(product=product, image=image)
        
        messages.success(request, 'Product added successfully')
        return redirect('product_list')
    
    categories = Category.objects.filter(is_deleted=False)
    return render(request, 'adminpanel/product_form.html', {'categories': categories})


@login_required
def product_edit(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_deleted=False)
    
    if request.method == 'POST':
        product.name = request.POST.get('name')
        product.description = request.POST.get('description')
        product.price = request.POST.get('price')
        category_id = request.POST.get('category')
        product.category = get_object_or_404(Category, id=category_id)
        
        images = request.FILES.getlist('images')
        if images:
            # Delete old images
            product.images.all().delete()
            
            if len(images) < 3:
                messages.error(request, 'Please upload at least 3 images')
                return redirect('product_edit', product_id=product_id)
            
            for image in images:
                ProductImage.objects.create(product=product, image=image)
        
        product.save()
        messages.success(request, 'Product updated successfully')
        return redirect('product_list')
    
    categories = Category.objects.filter(is_deleted=False)
    return render(request, 'adminpanel/product_form.html', {
        'product': product,
        'categories': categories
    })


@login_required
def product_delete(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        product.is_deleted = True
        product.save()
        messages.success(request, 'Product deleted successfully')
    
    return redirect('product_list')