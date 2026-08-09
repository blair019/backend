from decimal import Decimal

from django.db import transaction

from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny

from .models import (
    Product,
    Category,
    Cart,
    CartItem,
    Order,
    OrderItem,
)

from .serializers import (
    RegisterSerializer,
    UserSerializer,
    ProductSerializer,
    CategorySerializer,
    CartItemSerializer,
    CartSerializer,
)


# =========================================================
# PRODUCTS
# =========================================================

@api_view(["GET"])
def get_products(request):
    products = Product.objects.all()

    serializer = ProductSerializer(
        products,
        many=True,
        context={"request": request},
    )

    return Response(serializer.data)


@api_view(["GET"])
def get_product(request, pk):
    try:
        product = Product.objects.get(id=pk)

        serializer = ProductSerializer(
            product,
            context={"request": request},
        )

        return Response(serializer.data)

    except Product.DoesNotExist:
        return Response(
            {
                "error": "Product not found"
            },
            status=status.HTTP_404_NOT_FOUND,
        )


# =========================================================
# CATEGORIES
# =========================================================

@api_view(["GET"])
def get_categories(request):
    categories = Category.objects.all()

    serializer = CategorySerializer(
        categories,
        many=True,
    )

    return Response(serializer.data)


# =========================================================
# GET CART
# =========================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_cart(request):
    cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    serializer = CartSerializer(
        cart,
        context={"request": request},
    )

    return Response(serializer.data)


# =========================================================
# ADD TO CART
# =========================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def add_to_cart(request):
    product_id = request.data.get("product_id")

    if not product_id:
        return Response(
            {
                "error": "Product ID is required"
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        product = Product.objects.get(
            id=product_id
        )

    except Product.DoesNotExist:
        return Response(
            {
                "error": "Product not found"
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
    )

    if not created:
        item.quantity += 1
        item.save()

    serializer = CartSerializer(
        cart,
        context={"request": request},
    )

    return Response(
        {
            "message": "Product added to cart",
            "cart": serializer.data,
        },
        status=status.HTTP_200_OK,
    )


# =========================================================
# REMOVE FROM CART
# =========================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def remove_from_cart(request):
    item_id = request.data.get("item_id")

    if not item_id:
        return Response(
            {
                "error": "Item ID is required"
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        item = CartItem.objects.get(
            id=item_id,
            cart__user=request.user,
        )

        item.delete()

        return Response(
            {
                "message": "Item removed from cart"
            },
            status=status.HTTP_200_OK,
        )

    except CartItem.DoesNotExist:
        return Response(
            {
                "error": "Cart item not found"
            },
            status=status.HTTP_404_NOT_FOUND,
        )


# =========================================================
# UPDATE CART QUANTITY
# =========================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def update_cart_quantity(request):
    item_id = request.data.get("item_id")
    quantity = request.data.get("quantity")

    if not item_id or quantity is None:
        return Response(
            {
                "error": "Item ID and quantity are required"
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        quantity = int(quantity)

    except (TypeError, ValueError):
        return Response(
            {
                "error": "Quantity must be a number"
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if quantity < 1:
        return Response(
            {
                "error": "Quantity must be at least 1"
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        item = CartItem.objects.get(
            id=item_id,
            cart__user=request.user,
        )

        item.quantity = quantity
        item.save()

        serializer = CartItemSerializer(
            item,
            context={"request": request},
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    except CartItem.DoesNotExist:
        return Response(
            {
                "error": "Cart item not found"
            },
            status=status.HTTP_404_NOT_FOUND,
        )


# =========================================================
# CREATE ORDER
# =========================================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_order(request):
    try:
        data = request.data

        name = (data.get("name") or "").strip()
        address = (data.get("address") or "").strip()
        phone = (data.get("phone") or "").strip()
        payment_method = (
                data.get("payment_method") or "COD"
        )

        # -------------------------------------------------
        # VALIDATION
        # -------------------------------------------------

        if not name:
            return Response(
                {
                    "error": "Name is required"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not address:
            return Response(
                {
                    "error": "Address is required"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not phone:
            return Response(
                {
                    "error": "Phone number is required"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not phone.isdigit():
            return Response(
                {
                    "error": "Phone number must contain numbers only"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(phone) < 10:
            return Response(
                {
                    "error": "Invalid phone number"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # GET USER CART
        # -------------------------------------------------

        cart, created = Cart.objects.get_or_create(
            user=request.user
        )

        # Convert to a list so we have the items before
        # clearing the cart.
        cart_items = list(
            cart.items
            .select_related("product")
            .all()
        )

        if len(cart_items) == 0:
            return Response(
                {
                    "error": "Cart is empty"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # TOTAL
        # -------------------------------------------------

        total = sum(
            (
                item.product.price *
                item.quantity
                for item in cart_items
            ),
            Decimal("0.00"),
        )

        # -------------------------------------------------
        # DATABASE TRANSACTION
        # -------------------------------------------------

        with transaction.atomic():

            # Your current Order model is known to have
            # user and total_amount.
            #
            # If name/address/etc. exist on the model,
            # they will also be saved.

            order_data = {
                "user": request.user,
                "total_amount": total,
            }

            order_fields = {
                field.name
                for field in Order._meta.fields
            }

            if "name" in order_fields:
                order_data["name"] = name

            if "address" in order_fields:
                order_data["address"] = address

            if "phone" in order_fields:
                order_data["phone"] = phone

            if "payment_method" in order_fields:
                order_data["payment_method"] = payment_method

            order = Order.objects.create(
                **order_data
            )

            # Create ALL order items
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.price,
                )

            # IMPORTANT:
            # This is OUTSIDE the for loop.
            cart.items.all().delete()

        return Response(
            {
                "message": "Order created successfully",
                "order_id": order.id,
                "total": total,
            },
            status=status.HTTP_201_CREATED,
        )

    except Exception as error:
        print("CREATE ORDER ERROR:", error)

        return Response(
            {
                "error": str(error)
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


# =========================================================
# GET CURRENT USER ORDERS
# =========================================================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_orders(request):
    orders = (
        Order.objects
        .filter(user=request.user)
        .order_by("-id")
    )

    result = []

    for order in orders:

        order_items = (
            OrderItem.objects
            .filter(order=order)
            .select_related("product")
        )

        items = []

        for item in order_items:
            product_image = ""

            if item.product and item.product.image:
                try:
                    product_image = (
                        request.build_absolute_uri(
                            item.product.image.url
                        )
                    )
                except (
                        ValueError,
                        AttributeError,
                ):
                    product_image = ""

            subtotal = (
                    item.price *
                    item.quantity
            )

            items.append(
                {
                    "id": item.id,

                    "product_id": (
                        item.product.id
                        if item.product
                        else None
                    ),

                    "product_name": (
                        item.product.name
                        if item.product
                        else "Product"
                    ),

                    "product_image":
                        product_image,

                    "price":
                        item.price,

                    "quantity":
                        item.quantity,

                    "subtotal":
                        subtotal,
                }
            )

        # These fields are optional.
        # If they don't exist yet in the Order model,
        # defaults are returned.

        created_at = getattr(
            order,
            "created_at",
            None,
        )

        order_status = getattr(
            order,
            "status",
            "Placed",
        )

        result.append(
            {
                "id":
                    order.id,

                "total_amount":
                    order.total_amount,

                "status":
                    order_status,

                "created_at": (
                    created_at.isoformat()
                    if created_at
                    else None
                ),

                "name": getattr(
                    order,
                    "name",
                    "",
                ),

                "address": getattr(
                    order,
                    "address",
                    "",
                ),

                "phone": getattr(
                    order,
                    "phone",
                    "",
                ),

                "payment_method": getattr(
                    order,
                    "payment_method",
                    "COD",
                ),

                "items":
                    items,
            }
        )

    return Response(
        result,
        status=status.HTTP_200_OK,
    )


# =========================================================
# REGISTER
# =========================================================

@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    serializer = RegisterSerializer(
        data=request.data
    )

    if serializer.is_valid():
        user = serializer.save()

        return Response(
            {
                "message":
                    "User Created Successfully",

                "user":
                    UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST,
    )