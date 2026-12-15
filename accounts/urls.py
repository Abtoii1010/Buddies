from django.urls import path
from . import views, paystack_views


urlpatterns = [

    # ACCOUNT

    path("csrf/", views.csrf_token, name="csrf_token"),

    path("register/", views.register, name="register"),

    path("login/", views.user_login, name="user_login"),

    path("save-profile/", views.save_profile, name="save_profile"),

    path("me/", views.current_user, name="current_user"),


    # CHAT

    path("conversations/", views.get_conversations, name="get_conversations"),

    path(
        "conversations/create/",
        views.create_conversation,
        name="create_conversation"
    ),

    path(
        "conversations/<int:conversation_id>/messages/",
        views.get_messages,
        name="get_messages"
    ),

    path(
        "conversations/<int:conversation_id>/send/",
        views.send_message,
        name="send_message"
    ),

    path(
        "conversations/<int:conversation_id>/delete/",
        views.delete_conversation,
        name="delete_conversation"
    ),


    # MEMORY

    path("memories/", views.get_memories, name="get_memories"),

    path(
        "memories/<int:memory_id>/delete/",
        views.delete_memory,
        name="delete_memory"
    ),

    path(
        "memories/clear/",
        views.clear_memories,
        name="clear_memories"
    ),


    # PAYMENTS

    path(
        "payments/prices/",
        paystack_views.subscription_prices,
        name="subscription_prices"
    ),

    path(
        "payments/initialize/",
        paystack_views.initialize_payment,
        name="initialize_payment"
    ),

    path(
        "payments/verify/",
        paystack_views.verify_payment,
        name="verify_payment"
    ),

]