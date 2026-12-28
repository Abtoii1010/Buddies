# Companion specialization and plan capabilities

This backend change preserves Buddies' existing companions, plan prices, daily message quotas, voice allowances, and subscription payment flow. There is no database migration.

## Capability matrix

| Capability | Free | Standard | Premium |
| --- | --- | --- | --- |
| Companion identity | Role-specific focus | Same focus + structured workflow | Same + alternatives, risk/assumptions and review |
| Anthropic history (messages) | 10 | 20 | 40 |
| Relevant saved memories (maximum) | 5 | 8 | 12 |
| Response token ceiling | 500 | 900 | 1600 |
| Rule-based fallback history (messages) | 40 | 60 | 80 |
| Fallback planning | Existing conversation behavior | Role-specific planning workflow | Workflow plus deeper review |
| Model setting | ANTHROPIC_FREE_MODEL | ANTHROPIC_STANDARD_MODEL | ANTHROPIC_PREMIUM_MODEL |

In Standard, a Motivator helps turn goals into milestones and progress measures; a Financial Coach builds a budget from supplied figures; an AI Assistant decomposes and prioritizes tasks. In Premium the same companions go further: consider setbacks and fallback actions, compare budget scenarios and assumptions, or review project dependencies, risks and acceptance criteria. The other seven roles have distinct focus areas and workflows too.

The user interface does not need to send a tier. The backend derives valid access from the Profile's actual subscription status and paid-through expiry. Expired, pending, or unknown subscriptions get Free capabilities; cancelled subscriptions continue to work until expiry. No payment or staff-only credentials are used to test the tier behavior.

## Deployment configuration (not applied by this patch)

Each tier can use a distinct Anthropic model by configuring the above environment variables on the backend. If unset, the current ANTHROPIC_MODEL is used for that tier, avoiding an unintended provider or cost change. Select available models for your Anthropic account and evaluate their cost/latency before enabling. Stronger model quality cannot be guaranteed by a prompt or token allowance alone.

The fallback is still a rule-based engine, not a large language model. Higher tiers unlock a more structured role-specific response to explicit planning requests and additional context; it cannot execute tasks or provide genuine expert-level reasoning. None of the companions claim to be licensed professionals, have unsupplied memories, or have external tool access.

## Test

With project dependencies installed in Python 3.12+, run in a local environment with no production DATABASE_URL or API keys:

```sh
DEBUG=True python manage.py test accounts.test_companion_policy
```

Tests exercise the actual chat endpoint for Free, Standard and Premium, using a mocked model provider, and without any API key (fallback). They verify all ten companion roles, capability limits, optional model routing, caller-supplied tier being ignored, expired and cancelled access, and ordinary casual behavior.

For live-model acceptance testing in a staging environment, compare the same role/task across the three plans; check accuracy, usefulness, quality of steps and trade-offs, not just response length. Explicitly test privacy and safety across all plans. No calls to a live model or actual billing system are required by this patch.
