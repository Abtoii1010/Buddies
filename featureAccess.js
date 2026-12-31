// =====================================================
// BUDDIES FEATURE ACCESS SYSTEM 2.0
// =====================================================
//
// Centralized frontend subscription management.
//
// The backend remains the authoritative source
// of subscription permissions.
//
// Browser storage must never grant paid access.
//
// =====================================================

// =====================================================
// PLAN HIERARCHY
// =====================================================

const BUDDIES_PLAN_LEVELS = Object.freeze({
  free: 1,
  standard: 2,
  premium: 3,
});

// =====================================================
// DEFAULT PLAN CONFIGURATION
// =====================================================

const BUDDIES_DEFAULT_PLANS = Object.freeze({
  free: {
    name: "Free",
    intelligence: "Essential",
    expertise: "Foundational",
    messages: 40,
    companions: 1,
    voiceMinutes: 0,
    replacements: 0,
    historyLimit: 10,
    memoryLimit: 5,
    maxResponseTokens: 500,
  },

  standard: {
    name: "Standard",
    intelligence: "Advanced",
    expertise: "Specialized",
    messages: 100,
    companions: 3,
    voiceMinutes: 20,
    replacements: 2,
    historyLimit: 25,
    memoryLimit: 10,
    maxResponseTokens: 800,
  },

  premium: {
    name: "Premium",
    intelligence: "Expert",
    expertise: "Advanced",
    messages: 250,
    companions: 10,
    voiceMinutes: 60,
    replacements: null,
    historyLimit: 50,
    memoryLimit: 20,
    maxResponseTokens: 1200,
  },
});

// =====================================================
// AVAILABLE FEATURES
// =====================================================

const features = Object.freeze({
  // FREE FEATURES

  aiChat: {
    name: "AI Conversations",
    plan: "free",
  },

  customPersonality: {
    name: "Custom Personality",
    plan: "free",
  },

  customInstructions: {
    name: "Custom Instructions",
    plan: "free",
  },

  basicHistory: {
    name: "Conversation History",
    plan: "free",
  },

  basicMemory: {
    name: "Companion Memory",
    plan: "free",
  },

  imageUnderstanding: {
    name: "Image Understanding",
    plan: "free",
  },

  essentialIntelligence: {
    name: "Essential Intelligence",
    plan: "free",
  },

  // STANDARD FEATURES

  advancedIntelligence: {
    name: "Advanced Intelligence",
    plan: "standard",
  },

  specializedExpertise: {
    name: "Specialized Companion Expertise",
    plan: "standard",
  },

  multipleCompanions: {
    name: "Multiple Companions",
    plan: "standard",
  },

  companionSwitching: {
    name: "Companion Switching",
    plan: "standard",
  },

  companionReplacement: {
    name: "Companion Replacement",
    plan: "standard",
  },

  enhancedMemory: {
    name: "Enhanced Companion Memory",
    plan: "standard",
  },

  enhancedPersonalization: {
    name: "Enhanced Personalization",
    plan: "standard",
  },

  extendedHistory: {
    name: "Extended Conversation Context",
    plan: "standard",
  },

  voiceChat: {
    name: "Voice Conversations",
    plan: "standard",
    available: false,
  },

  // PREMIUM FEATURES

  expertIntelligence: {
    name: "Expert Intelligence",
    plan: "premium",
  },

  advancedExpertise: {
    name: "Advanced Companion Expertise",
    plan: "premium",
  },

  longTermMemory: {
    name: "Advanced Long-Term Memory",
    plan: "premium",
  },

  deepPersonalization: {
    name: "Deep Personalization",
    plan: "premium",
  },

  extendedContext: {
    name: "Extended Conversation Context",
    plan: "premium",
  },

  unlimitedReplacements: {
    name: "Unlimited Companion Replacements",
    plan: "premium",
  },

  allCompanions: {
    name: "All Ten Companion Slots",
    plan: "premium",
  },

  advancedCharacters: {
    name: "Advanced Character Customisation",
    plan: "premium",
    available: false,
  },
});

// =====================================================
// INTERNAL SUBSCRIPTION STATE
// =====================================================

let userPlan = "free";

let buddiesSubscriptionState = {
  authenticated: false,
  initialized: false,
  plan: "free",
  status: "free",
  expiresAt: null,
  activeCompanion: "",
  selectedCompanions: [],
  accessibleCompanions: [],
  lockedCompanions: [],
  capabilities: {},
  planCapabilities: {},
};

// =====================================================
// GENERAL HELPERS
// =====================================================

function normalizeBuddiesPlan(plan) {
  if (typeof plan !== "string") {
    return "free";
  }

  const normalized = plan.trim().toLowerCase();

  return Object.prototype.hasOwnProperty.call(BUDDIES_PLAN_LEVELS, normalized)
    ? normalized
    : "free";
}

function cloneBuddiesData(data) {
  return JSON.parse(JSON.stringify(data));
}

function normalizeBuddiesCompanions(companions) {
  if (!Array.isArray(companions)) {
    return [];
  }

  return [
    ...new Set(
      companions.filter(
        (companion) =>
          typeof companion === "string" && companion.trim().length > 0,
      ),
    ),
  ];
}

function getBuddiesNumber(value, fallback = 0) {
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0) {
    return fallback;
  }

  return value;
}

function getBuddiesPlanName(plan) {
  return BUDDIES_DEFAULT_PLANS[normalizeBuddiesPlan(plan)].name;
}

// =====================================================
// EFFECTIVE SUBSCRIPTION
// =====================================================

function getCurrentPlan() {
  if (!buddiesSubscriptionState.authenticated) {
    return "free";
  }

  const plan = normalizeBuddiesPlan(buddiesSubscriptionState.plan);

  if (plan === "free") {
    return "free";
  }

  const status = buddiesSubscriptionState.status;

  if (status !== "active" && status !== "cancelled") {
    return "free";
  }

  const expiry = Date.parse(buddiesSubscriptionState.expiresAt);

  if (!Number.isFinite(expiry) || expiry <= Date.now()) {
    return "free";
  }

  return plan;
}

function hasPaidSubscription() {
  return getCurrentPlan() !== "free";
}

function hasStandardAccess() {
  return BUDDIES_PLAN_LEVELS[getCurrentPlan()] >= BUDDIES_PLAN_LEVELS.standard;
}

function hasPremiumAccess() {
  return getCurrentPlan() === "premium";
}

function hasPlanAccess(requiredPlan) {
  if (
    typeof requiredPlan !== "string" ||
    !Object.prototype.hasOwnProperty.call(BUDDIES_PLAN_LEVELS, requiredPlan)
  ) {
    return false;
  }

  return (
    BUDDIES_PLAN_LEVELS[getCurrentPlan()] >= BUDDIES_PLAN_LEVELS[requiredPlan]
  );
}

// =====================================================
// SUBSCRIPTION CHANGE EVENT
// =====================================================

function notifyBuddiesSubscriptionChange() {
  userPlan = getCurrentPlan();

  if (typeof window !== "undefined" && typeof CustomEvent !== "undefined") {
    window.dispatchEvent(
      new CustomEvent("buddies:subscription-changed", {
        detail: getSubscriptionState(),
      }),
    );
  }
}

// =====================================================
// INITIALIZE FROM BACKEND USER RESPONSE
// =====================================================

function initializeFeatureAccess(response) {
  if (!response || typeof response !== "object" || response.success === false) {
    resetFeatureAccess();

    return false;
  }

  const user = response.user || response;

  if (!user || typeof user !== "object" || !user.id) {
    resetFeatureAccess();

    return false;
  }

  const capabilities =
    user.capabilities && typeof user.capabilities === "object"
      ? cloneBuddiesData(user.capabilities)
      : {};

  buddiesSubscriptionState = {
    authenticated: true,

    initialized: true,

    plan: normalizeBuddiesPlan(user.plan),

    status: user.subscriptionStatus || "free",

    expiresAt: user.subscriptionExpiresAt || null,

    activeCompanion: user.activeCompanion || "",

    selectedCompanions: normalizeBuddiesCompanions(user.selectedCompanions),

    accessibleCompanions: normalizeBuddiesCompanions(user.accessibleCompanions),

    lockedCompanions: normalizeBuddiesCompanions(user.lockedCompanions),

    capabilities: capabilities,

    planCapabilities:
      user.planCapabilities && typeof user.planCapabilities === "object"
        ? cloneBuddiesData(user.planCapabilities)
        : {},
  };

  notifyBuddiesSubscriptionChange();

  return true;
}

// =====================================================
// RESET ON LOGOUT OR AUTHENTICATION FAILURE
// =====================================================

function resetFeatureAccess() {
  buddiesSubscriptionState = {
    authenticated: false,
    initialized: false,
    plan: "free",
    status: "free",
    expiresAt: null,
    activeCompanion: "",
    selectedCompanions: [],
    accessibleCompanions: [],
    lockedCompanions: [],
    capabilities: {},
    planCapabilities: {},
  };

  notifyBuddiesSubscriptionChange();
}

// =====================================================
// UPDATE COMPANION MANAGEMENT STATE
// =====================================================

function updateCompanionAccess(response) {
  if (
    !buddiesSubscriptionState.authenticated ||
    !response ||
    response.success !== true
  ) {
    return false;
  }

  if (Array.isArray(response.selectedCompanions)) {
    buddiesSubscriptionState.selectedCompanions = normalizeBuddiesCompanions(
      response.selectedCompanions,
    );
  }

  if (Array.isArray(response.accessibleCompanions)) {
    buddiesSubscriptionState.accessibleCompanions = normalizeBuddiesCompanions(
      response.accessibleCompanions,
    );
  }

  if (Array.isArray(response.lockedCompanions)) {
    buddiesSubscriptionState.lockedCompanions = normalizeBuddiesCompanions(
      response.lockedCompanions,
    );
  }

  if (typeof response.activeCompanion === "string") {
    buddiesSubscriptionState.activeCompanion = response.activeCompanion;
  }

  if (response.capabilities && typeof response.capabilities === "object") {
    buddiesSubscriptionState.capabilities = cloneBuddiesData(
      response.capabilities,
    );

    // Companion responses may downgrade access,
    // but cannot grant a higher subscription.

    const reportedPlan = normalizeBuddiesPlan(response.capabilities.plan);

    if (
      BUDDIES_PLAN_LEVELS[reportedPlan] <
      BUDDIES_PLAN_LEVELS[buddiesSubscriptionState.plan]
    ) {
      buddiesSubscriptionState.plan = reportedPlan;
    }
  }

  notifyBuddiesSubscriptionChange();

  return true;
}

// =====================================================
// GET SUBSCRIPTION STATE
// =====================================================

function getSubscriptionState() {
  return cloneBuddiesData({
    ...buddiesSubscriptionState,

    plan: getCurrentPlan(),

    planName: getBuddiesPlanName(getCurrentPlan()),

    accessibleCompanions: getAccessibleCompanions(),

    lockedCompanions: getLockedCompanions(),

    intelligence: getIntelligenceCapabilities(),
  });
}

function isFeatureAccessInitialized() {
  return buddiesSubscriptionState.initialized;
}

// =====================================================
// PLAN CAPABILITIES
// =====================================================

function getPlanCapabilities(plan = getCurrentPlan()) {
  const normalized = normalizeBuddiesPlan(plan);

  const serverPlan = buddiesSubscriptionState.planCapabilities[normalized];

  if (serverPlan && typeof serverPlan === "object") {
    return cloneBuddiesData(serverPlan);
  }

  const defaults = BUDDIES_DEFAULT_PLANS[normalized];

  return {
    plan: normalized,

    planName: defaults.name,

    dailyMessageLimit: defaults.messages,

    companionLimit: defaults.companions,

    monthlyVoiceLimit: defaults.voiceMinutes,

    replacementLimit: defaults.replacements,

    unlimitedReplacements: defaults.replacements === null,

    intelligence: {
      intelligenceName: defaults.intelligence,

      expertiseLevel: defaults.expertise.toLowerCase(),

      historyLimit: defaults.historyLimit,

      memoryLimit: defaults.memoryLimit,

      maxResponseTokens: defaults.maxResponseTokens,
    },
  };
}

function getAllPlanCapabilities() {
  return {
    free: getPlanCapabilities("free"),

    standard: getPlanCapabilities("standard"),

    premium: getPlanCapabilities("premium"),
  };
}

// =====================================================
// INTELLIGENCE CAPABILITIES
// =====================================================

function getIntelligenceCapabilities() {
  const plan = getCurrentPlan();

  const capabilities = buddiesSubscriptionState.capabilities;

  if (
    capabilities.plan === plan &&
    capabilities.intelligence &&
    typeof capabilities.intelligence === "object"
  ) {
    return cloneBuddiesData(capabilities.intelligence);
  }

  return getPlanCapabilities(plan).intelligence;
}

function getIntelligenceName() {
  return getIntelligenceCapabilities().intelligenceName;
}

function getExpertiseLevel() {
  return getIntelligenceCapabilities().expertiseLevel;
}

function getMemoryLimit() {
  return getBuddiesNumber(getIntelligenceCapabilities().memoryLimit, 5);
}

function getHistoryLimit() {
  return getBuddiesNumber(getIntelligenceCapabilities().historyLimit, 10);
}

// =====================================================
// COMPANION ACCESS
// =====================================================

function getSelectedCompanions() {
  return [...buddiesSubscriptionState.selectedCompanions];
}

function getAccessibleCompanions() {
  if (!buddiesSubscriptionState.authenticated) {
    return [];
  }

  const plan = getCurrentPlan();

  const limit = getBuddiesNumber(getPlanCapabilities(plan).companionLimit, 1);

  const selected = getSelectedCompanions();

  let accessible = buddiesSubscriptionState.accessibleCompanions.filter(
    (companion) => selected.includes(companion),
  );

  // The locally observed expiry may precede
  // the next backend refresh.

  if (plan === "free") {
    const active = buddiesSubscriptionState.activeCompanion;

    if (accessible.includes(active)) {
      return [active];
    }
  }

  return accessible.slice(0, limit);
}

function getLockedCompanions() {
  const accessible = getAccessibleCompanions();

  return getSelectedCompanions().filter(
    (companion) => !accessible.includes(companion),
  );
}

function canAccessCompanion(companion) {
  return getAccessibleCompanions().includes(companion);
}

function isCompanionLocked(companion) {
  return getLockedCompanions().includes(companion);
}

function getCompanionLimit() {
  return getBuddiesNumber(getPlanCapabilities().companionLimit, 1);
}

function getRemainingCompanionSlots() {
  return Math.max(0, getCompanionLimit() - getSelectedCompanions().length);
}

function canAddCompanion() {
  if (!hasStandardAccess()) {
    return false;
  }

  return (
    buddiesSubscriptionState.capabilities.canAddCompanion === true &&
    getRemainingCompanionSlots() > 0
  );
}

function canSwitchCompanion(companion) {
  return (
    buddiesSubscriptionState.authenticated && canAccessCompanion(companion)
  );
}

// =====================================================
// MESSAGE ALLOWANCES
// =====================================================

function getMessageAllowance() {
  const capabilities = buddiesSubscriptionState.capabilities;

  const limit = getBuddiesNumber(getPlanCapabilities().dailyMessageLimit, 40);

  const used = getBuddiesNumber(capabilities.messagesUsed, 0);

  const remaining = Math.max(0, limit - used);

  return {
    limit,

    used,

    remaining,

    available:
      buddiesSubscriptionState.authenticated &&
      capabilities.canSendMessage === true &&
      remaining > 0,
  };
}

function canSendMessage() {
  return getMessageAllowance().available;
}

// =====================================================
// UPDATE MESSAGE USAGE AFTER CHAT RESPONSE
// =====================================================

function updateFeatureMessageUsage(response) {
  if (
    !buddiesSubscriptionState.authenticated ||
    !response ||
    response.success !== true
  ) {
    return false;
  }

  const usage = response.usage || response;

  if (
    typeof usage.messagesUsed !== "number" ||
    !Number.isFinite(usage.messagesUsed) ||
    usage.messagesUsed < 0
  ) {
    return false;
  }

  const limit = getBuddiesNumber(getPlanCapabilities().dailyMessageLimit, 40);

  const used = usage.messagesUsed;

  const remaining = Math.max(0, limit - used);

  buddiesSubscriptionState.capabilities.messagesUsed = used;

  buddiesSubscriptionState.capabilities.messagesRemaining = remaining;

  buddiesSubscriptionState.capabilities.canSendMessage = remaining > 0;

  notifyBuddiesSubscriptionChange();

  return true;
}

// =====================================================
// VOICE ALLOWANCES
// =====================================================

function getVoiceAllowance() {
  const capabilities = buddiesSubscriptionState.capabilities;

  const limit = getBuddiesNumber(getPlanCapabilities().monthlyVoiceLimit, 0);

  const used = getBuddiesNumber(capabilities.voiceMinutesUsed, 0);

  const remaining = Math.max(0, limit - used);

  return {
    limit,

    used,

    remaining,

    available:
      buddiesSubscriptionState.authenticated &&
      hasStandardAccess() &&
      capabilities.voiceAllowanceAvailable === true &&
      remaining > 0,
  };
}

function canUseVoice() {
  return canUseFeature("voiceChat") && getVoiceAllowance().available;
}

// =====================================================
// COMPANION REPLACEMENT ALLOWANCES
// =====================================================

function getReplacementAllowance() {
  const capabilities = buddiesSubscriptionState.capabilities;

  const plan = getPlanCapabilities();

  const unlimited = plan.unlimitedReplacements === true;

  const used = getBuddiesNumber(capabilities.replacementsUsed, 0);

  const limit = unlimited ? null : getBuddiesNumber(plan.replacementLimit, 0);

  const remaining = unlimited ? null : Math.max(0, limit - used);

  return {
    limit,

    used,

    remaining,

    unlimited,

    available:
      buddiesSubscriptionState.authenticated &&
      hasStandardAccess() &&
      capabilities.canReplaceCompanion === true &&
      (unlimited || remaining > 0),
  };
}

function canReplaceCompanion() {
  return getReplacementAllowance().available;
}

// =====================================================
// FEATURE ACCESS
// =====================================================

function canUseFeature(featureName) {
  if (!Object.prototype.hasOwnProperty.call(features, featureName)) {
    return false;
  }

  const feature = features[featureName];

  if (feature.available === false) {
    return false;
  }

  if (!hasPlanAccess(feature.plan)) {
    return false;
  }

  switch (featureName) {
    case "companionSwitching":
      return getAccessibleCompanions().length > 1;

    case "companionReplacement":
      return canReplaceCompanion();

    default:
      return true;
  }
}

// =====================================================
// FEATURE INFORMATION
// =====================================================

function getFeatureDetails(featureName) {
  if (!Object.prototype.hasOwnProperty.call(features, featureName)) {
    return null;
  }

  const feature = features[featureName];

  return {
    name: feature.name,

    requiredPlan: feature.plan,

    requiredPlanName: getBuddiesPlanName(feature.plan),

    available: feature.available !== false,

    accessible: canUseFeature(featureName),
  };
}

// =====================================================
// HANDLE RESTRICTED FEATURES
// =====================================================

function handleFeatureAccess(featureName) {
  const feature = getFeatureDetails(featureName);

  if (!feature) {
    return false;
  }

  if (feature.accessible) {
    return true;
  }

  if (!feature.available) {
    alert(feature.name + " is not available yet.");

    return false;
  }

  if (!hasPlanAccess(feature.requiredPlan)) {
    alert(
      feature.name +
        " requires the " +
        feature.requiredPlanName +
        " plan or higher.",
    );

    return false;
  }

  if (featureName === "companionReplacement") {
    alert(
      "Your companion replacement allowance " + "is currently unavailable.",
    );

    return false;
  }

  if (featureName === "companionSwitching") {
    alert("You do not have another accessible " + "companion to switch to.");

    return false;
  }

  alert(feature.name + " is currently unavailable.");

  return false;
}

// =====================================================
// PUBLIC BUDDIES FEATURE ACCESS API
// =====================================================

window.BuddiesFeatureAccess = Object.freeze({
  initialize: initializeFeatureAccess,

  reset: resetFeatureAccess,

  updateCompanions: updateCompanionAccess,

  updateMessageUsage: updateFeatureMessageUsage,

  isInitialized: isFeatureAccessInitialized,

  getState: getSubscriptionState,

  getCurrentPlan,

  getPlanCapabilities,

  getAllPlanCapabilities,

  hasPlanAccess,

  hasPaidSubscription,

  hasStandardAccess,

  hasPremiumAccess,

  getIntelligenceCapabilities,

  getIntelligenceName,

  getExpertiseLevel,

  getMemoryLimit,

  getHistoryLimit,

  getSelectedCompanions,

  getAccessibleCompanions,

  getLockedCompanions,

  canAccessCompanion,

  isCompanionLocked,

  getCompanionLimit,

  getRemainingCompanionSlots,

  canAddCompanion,

  canSwitchCompanion,

  getMessageAllowance,

  canSendMessage,

  getVoiceAllowance,

  canUseVoice,

  getReplacementAllowance,

  canReplaceCompanion,

  canUseFeature,

  getFeatureDetails,

  handleFeatureAccess,
});

// =====================================================
// INITIAL STATUS
// =====================================================

console.info("Buddies Feature Access System 2.0 loaded.");
