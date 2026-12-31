from django.urls import path

from . import views, paystack_views


urlpatterns = [

    # AUTHENTICATION

    path("csrf/", views.csrf_token, name="csrf_token"),

    path("register/", views.register, name="register"),

    path("login/", views.user_login, name="user_login"),
    path("password/change/", views.change_password, name="change_password"),

    path("logout/", views.user_logout, name="user_logout"),

    path("save-profile/", views.save_profile, name="save_profile"),

    path("me/", views.current_user, name="current_user"),


    # COMPANIONS

    path("companions/add/", views.add_companion, name="add_companion"),

    path("companions/switch/", views.switch_companion, name="switch_companion"),

    path("companions/remove/", views.remove_companion, name="remove_companion"),

    path("companions/replace/", views.replace_companion, name="replace_companion"),

    path("companions/settings/", views.update_companion_settings, name="update_companion_settings"),


    # CONVERSATIONS

    path("conversations/", views.get_conversations, name="get_conversations"),

    path("conversations/create/", views.create_conversation, name="create_conversation"),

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


    # MEMORIES

    path("memories/", views.get_memories, name="get_memories"),

    path(
        "memories/<int:memory_id>/delete/",
        views.delete_memory,
        name="delete_memory"
    ),

    path("memories/clear/", views.clear_memories, name="clear_memories"),


    # PAYMENTS

    path(
        "payments/prices/",
        paystack_views.subscription_prices,
        name="subscription_prices"
    ),
    path(
        "payments/cancel/",
        paystack_views.cancel_subscription,
        name="cancel_subscription"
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

    path(
        "payments/webhook/",
        paystack_views.paystack_webhook,
        name="paystack_webhook"
    ),

]

# BUDDIES GOAL MANAGEMENT API

from . import goal_views

urlpatterns += [
    path(
        "goals/",
        goal_views.goals_view,
        name="goals",
    ),
    path(
        "goals/preferences/",
        goal_views.goal_preferences_view,
        name="goal-preferences",
    ),
    path(
        "goals/clear/",
        goal_views.goals_clear_view,
        name="goals-clear",
    ),
    path(
        "goals/<int:goal_id>/",
        goal_views.goal_detail_view,
        name="goal-detail",
    ),
    path(
        "goals/<int:goal_id>/progress/",
        goal_views.goal_progress_view,
        name="goal-progress",
    ),
    path(
        "goals/<int:goal_id>/status/",
        goal_views.goal_status_view,
        name="goal-status",
    ),
    path(
        "goals/<int:goal_id>/delete/",
        goal_views.goal_delete_view,
        name="goal-delete",
    ),
]
