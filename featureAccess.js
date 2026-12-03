// ===================================
// BUDDIES FEATURE ACCESS SYSTEM
// ===================================

// DEFAULT USER PLAN

const userPlan = sessionStorage.getItem("userPlan") || "free";

// ===================================
// AVAILABLE FEATURES
// ===================================

const features = {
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
    name: "Basic Conversation History",
    plan: "free",
  },

  // FUTURE PREMIUM FEATURES

  longTermMemory: {
    name: "Advanced Long-Term Memory",
    plan: "premium",
  },

  voiceChat: {
    name: "Voice Conversations",
    plan: "premium",
  },

  advancedCharacters: {
    name: "Advanced Character Customisation",
    plan: "premium",
  },
};

// ===================================
// CHECK FEATURE ACCESS
// ===================================

function canUseFeature(featureName) {
  const feature = features[featureName];

  if (!feature) {
    return false;
  }

  if (feature.plan === "free") {
    return true;
  }

  return userPlan === "premium";
}

// ===================================
// HANDLE RESTRICTED FEATURES
// ===================================

function handleFeatureAccess(featureName) {
  if (canUseFeature(featureName)) {
    return true;
  }

  const feature = features[featureName];

  alert(feature.name + " is currently available on the Premium plan.");

  return false;
}
