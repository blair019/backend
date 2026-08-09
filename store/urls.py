from django.urls import path

from . import views

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)


urlpatterns = [

    # =========================
    # AUTH
    # =========================

    path(
        "register/",
        views.register_view,
        name="register",
    ),

    path(
        "token/",
        TokenObtainPairView.as_view(),
        name="token_obtain_pair",
    ),

    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token_refresh",
    ),


    # =========================
    # PRODUCTS
    # =========================

    path(
        "products/",
        views.get_products,
        name="products",
    ),

    path(
        "product/<int:pk>",
        views.get_product,
        name="product-detail",
    ),

    path(
        "categories/",
        views.get_categories,
        name="categories",
    ),


    # =========================
    # CART
    # =========================

    path(
        "cart/",
        views.get_cart,
        name="cart",
    ),

    path(
        "cart/add/",
        views.add_to_cart,
        name="cart-add",
    ),

    path(
        "cart/remove/",
        views.remove_from_cart,
        name="cart-remove",
    ),

    path(
        "cart/update/",
        views.update_cart_quantity,
        name="cart-update",
    ),


    # =========================
    # ORDERS
    # =========================

    path(
        "order/create/",
        views.create_order,
        name="order-create",
    ),

    path(
        "orders/",
        views.get_orders,
        name="orders",
    ),
]