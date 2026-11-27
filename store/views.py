from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Product, Category, Customer, Order, OrderItem
from .forms import ProductForm, CategoryForm, CustomerCheckoutForm, OrderStatusForm

def product_list(request):
    query = request.GET.get('q', '')
    category_id = request.GET.get('category', '')
    products = Product.objects.all()
    categories = Category.objects.all()
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category_id:
        products = products.filter(category_id=category_id)
    cart_count = sum(request.session.get('cart', {}).values())
    return render(request, 'store/product_list.html', {'products': products, 'categories': categories, 'query': query, 'selected_category': category_id, 'cart_count': cart_count})

def product_create(request):
    form = ProductForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('product_list')
    return render(request, 'store/product_form.html', {'form': form, 'title': 'Add New Product'})

def category_create(request):
    form = CategoryForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('product_list')
    return render(request, 'store/product_form.html', {'form': form, 'title': 'Add New Category'})

def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if form.is_valid():
        form.save()
        return redirect('product_list')
    return render(request, 'store/product_form.html', {'form': form, 'title': 'Edit Product'})

def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        return redirect('product_list')
    return render(request, 'store/product_confirm_delete.html', {'product': product})

def add_to_cart(request, pk):
    cart = request.session.get('cart', {})
    cart[str(pk)] = cart.get(str(pk), 0) + 1
    request.session['cart'] = cart
    return redirect('view_cart')

def remove_from_cart(request, pk):
    cart = request.session.get('cart', {})
    if str(pk) in cart:
        del cart[str(pk)]
        request.session['cart'] = cart
    return redirect('view_cart')

def view_cart(request):
    cart = request.session.get('cart', {})
    cart_items, total = [], 0
    for pk_str, quantity in cart.items():
        product = get_object_or_404(Product, pk=int(pk_str))
        subtotal = product.price * quantity
        total += subtotal
        cart_items.append({'product': product, 'quantity': quantity, 'subtotal': subtotal})
    form = CustomerCheckoutForm(request.POST or None)
    if request.method == 'POST' and form.is_valid() and cart_items:
        customer, _ = Customer.objects.update_or_create(email=form.cleaned_data['email'], defaults={'full_name': form.cleaned_data['full_name'], 'phone': form.cleaned_data['phone'], 'address': form.cleaned_data['address']})
        order = Order.objects.create(customer=customer, total_price=total)
        for item in cart_items:
            OrderItem.objects.create(order=order, product=item['product'], quantity=item['quantity'], price=item['product'].price)
            item['product'].stock = max(0, item['product'].stock - item['quantity'])
            item['product'].save()
        request.session['cart'] = {}
        return redirect('order_list')
    return render(request, 'store/cart.html', {'cart_items': cart_items, 'total': total, 'form': form})

def order_list(request):
    orders = Order.objects.all().order_by('-created_at')
    if request.method == 'POST':
        order = get_object_or_404(Order, id=request.POST.get('order_id'))
        form = OrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            return redirect('order_list')
    return render(request, 'store/order_list.html', {'orders': orders, 'status_choices': Order.STATUS_CHOICES})

def register_view(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('product_list')
    return render(request, 'store/auth_form.html', {'form': form, 'title': 'Create an Account', 'btn_text': 'Register'})

def login_view(request):
    form = AuthenticationForm(request, data=request.POST or None)
    if form.is_valid():
        login(request, form.get_user())
        return redirect('product_list')
    return render(request, 'store/auth_form.html', {'form': form, 'title': 'Welcome Back - Sign In', 'btn_text': 'Login'})

def logout_view(request):
    logout(request)
    return redirect('product_list')
