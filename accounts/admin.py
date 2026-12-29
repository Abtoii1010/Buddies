from django.contrib import admin

from .models import Profile, AIUsageRecord


# ==========================================
# USER PROFILE ADMINISTRATION
# ==========================================

admin.site.register(Profile)


# ==========================================
# AI USAGE ADMINISTRATION
# ==========================================

@admin.register(AIUsageRecord)
class AIUsageRecordAdmin(admin.ModelAdmin):

    # ======================================
    # TABLE COLUMNS
    # ======================================

    list_display = (

        "id",

        "created_at",

        "user_id",

        "plan",

        "companion_type",

        "model",

        "input_tokens",

        "output_tokens",

        "total_tokens",

        "display_cost_usd",

        "display_cost_ngn",

        "pricing_available",
    )

    # ======================================
    # FILTERS
    # ======================================

    list_filter = (

        "plan",

        "companion_type",

        "provider",

        "model",

        "pricing_available",

        "created_at",
    )

    # ======================================
    # SEARCH
    # ======================================

    search_fields = (

        "user__username",

        "user__email",

        "companion_type",

        "model",

        "provider_response_id",
    )

    # ======================================
    # DISPLAY CONFIGURATION
    # ======================================

    ordering = ("-created_at",)

    date_hierarchy = "created_at"

    list_per_page = 50

    list_select_related = (
        "user",
        "conversation",
    )

    show_full_result_count = False

    actions = None

    # ======================================
    # READ-ONLY FIELDS
    # ======================================

    readonly_fields = (

        "user",

        "conversation",

        "plan",

        "companion_type",

        "provider",

        "model",

        "provider_response_id",

        "input_tokens",

        "output_tokens",

        "total_tokens",

        "cache_creation_input_tokens",

        "cache_read_input_tokens",

        "input_cost_usd",

        "output_cost_usd",

        "total_cost_usd",

        "total_cost_ngn",

        "pricing_available",

        "created_at",
    )

    # ======================================
    # ORGANIZED RECORD DETAILS
    # ======================================

    fieldsets = (

        (
            "User and Conversation",
            {
                "fields": (
                    "user",
                    "conversation",
                )
            },
        ),

        (
            "Subscription and Companion",
            {
                "fields": (
                    "plan",
                    "companion_type",
                )
            },
        ),

        (
            "AI Provider",
            {
                "fields": (
                    "provider",
                    "model",
                    "provider_response_id",
                )
            },
        ),

        (
            "Token Consumption",
            {
                "fields": (
                    "input_tokens",
                    "output_tokens",
                    "total_tokens",
                    "cache_creation_input_tokens",
                    "cache_read_input_tokens",
                )
            },
        ),

        (
            "Financial Information",
            {
                "fields": (
                    "input_cost_usd",
                    "output_cost_usd",
                    "total_cost_usd",
                    "total_cost_ngn",
                    "pricing_available",
                )
            },
        ),

        (
            "Record Information",
            {
                "fields": (
                    "created_at",
                )
            },
        ),
    )

    # ======================================
    # FORMATTED USD COST
    # ======================================

    @admin.display(
        description="Cost (USD)",
        ordering="total_cost_usd",
    )
    def display_cost_usd(self, obj):

        if obj.total_cost_usd is None:
            return "Unknown"

        return f"${obj.total_cost_usd:,.8f}"

    # ======================================
    # FORMATTED NGN COST
    # ======================================

    @admin.display(
        description="Cost (NGN)",
        ordering="total_cost_ngn",
    )
    def display_cost_ngn(self, obj):

        if obj.total_cost_ngn is None:
            return "Unknown"

        return f"₦{obj.total_cost_ngn:,.2f}"

    # ======================================
    # ADMINISTRATIVE SECURITY
    # ======================================

    def has_module_permission(self, request):

        return bool(
            request.user.is_active
            and request.user.is_superuser
        )

    def has_view_permission(
        self,
        request,
        obj=None,
    ):

        return bool(
            request.user.is_active
            and request.user.is_superuser
        )

    def has_add_permission(self, request):

        return False

    def has_change_permission(
        self,
        request,
        obj=None,
    ):

        return False

    def has_delete_permission(
        self,
        request,
        obj=None,
    ):

        return False