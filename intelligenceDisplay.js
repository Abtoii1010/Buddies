(function () {
  "use strict";

  // ============================================
  // BUDDIES INTELLIGENCE DISPLAY ENGINE
  // VERSION 2.0
  // ============================================

  const INTELLIGENCE_TIERS = Object.freeze({
    free: Object.freeze({
      plan: "free",
      name: "Essential",
      level: 1,
      icon: "✦",
      expertise: "Foundational",
      className: "essential",
      tagline: "Meaningful everyday companionship",
      description:
        "Everyday intelligence for meaningful conversations, practical assistance and emotional support.",
      upgradeTitle: "Discover Advanced Intelligence",
      upgradeDescription:
        "Unlock expanded expertise, richer conversations and deeper personalization with Standard.",
      nextPlan: "standard",
    }),

    standard: Object.freeze({
      plan: "standard",
      name: "Advanced",
      level: 2,
      icon: "✦✦",
      expertise: "Specialized",
      className: "advanced",
      tagline: "A deeper connection",
      description:
        "Enhanced companion expertise, extended conversation context and deeper personalization.",
      upgradeTitle: "Discover Expert Intelligence",
      upgradeDescription:
        "Explore Premium for advanced expertise, extended context and deeper memory personalization.",
      nextPlan: "premium",
    }),

    premium: Object.freeze({
      plan: "premium",
      name: "Expert",
      level: 3,
      icon: "✦✦✦",
      expertise: "Advanced",
      className: "expert",
      tagline: "The complete Buddies experience",
      description:
        "Our highest companion configuration, with advanced expertise, extended context and deeper memory personalization.",
      upgradeTitle: "",
      upgradeDescription: "",
      nextPlan: null,
    }),
  });

  // ============================================
  // FEATURE ACCESS CONNECTION
  // ============================================

  function getFeatureAccess() {
    return window.BuddiesFeatureAccess || null;
  }

  function isAuthenticated() {
    const engine = getFeatureAccess();

    return Boolean(engine && engine.isInitialized());
  }

  function normalizePlan(plan) {
    const normalized = String(plan || "")
      .trim()
      .toLowerCase();

    return Object.prototype.hasOwnProperty.call(INTELLIGENCE_TIERS, normalized)
      ? normalized
      : "free";
  }

  function normalizeTheme(theme) {
    return ["light", "dark", "auto"].includes(theme) ? theme : "auto";
  }

  function getCurrentPlan() {
    const engine = getFeatureAccess();

    if (!engine || !engine.isInitialized()) {
      return "free";
    }

    return normalizePlan(engine.getCurrentPlan());
  }

  // ============================================
  // INTELLIGENCE INFORMATION
  // ============================================

  function getTier(plan = getCurrentPlan()) {
    return {
      ...INTELLIGENCE_TIERS[normalizePlan(plan)],
    };
  }

  function getAllTiers() {
    return {
      free: getTier("free"),
      standard: getTier("standard"),
      premium: getTier("premium"),
    };
  }

  function normalizeCapabilityNumber(value) {
    if (
      value === null ||
      value === undefined ||
      value === "" ||
      typeof value === "boolean"
    ) {
      return null;
    }

    const number = Number(value);

    return Number.isSafeInteger(number) && number >= 0 ? number : null;
  }

  function getCapabilities(plan = getCurrentPlan()) {
    const normalized = normalizePlan(plan);

    const tier = getTier(normalized);

    const engine = getFeatureAccess();

    let intelligence = {};

    if (engine) {
      if (isAuthenticated() && normalized === getCurrentPlan()) {
        intelligence = engine.getIntelligenceCapabilities() || {};
      } else {
        const capabilities = engine.getPlanCapabilities(normalized);

        intelligence = capabilities?.intelligence || {};
      }
    }

    return {
      ...tier,

      name: intelligence.intelligenceName || tier.name,

      expertise: intelligence.expertiseLevel || tier.expertise,

      historyLimit: normalizeCapabilityNumber(intelligence.historyLimit),

      memoryLimit: normalizeCapabilityNumber(intelligence.memoryLimit),

      maxResponseTokens: normalizeCapabilityNumber(
        intelligence.maxResponseTokens,
      ),
    };
  }

  function getIntelligenceProfile(plan = getCurrentPlan()) {
    const normalized = normalizePlan(plan);

    return {
      plan: normalized,

      tier: getTier(normalized),

      capabilities: getCapabilities(normalized),

      upgrade: getUpgradeRecommendation(normalized),
    };
  }

  function getUpgradeRecommendation(plan = getCurrentPlan()) {
    const tier = getTier(plan);

    return {
      available: Boolean(tier.nextPlan),

      currentPlan: tier.plan,

      nextPlan: tier.nextPlan,

      title: tier.upgradeTitle,

      description: tier.upgradeDescription,
    };
  }

  // ============================================
  // CAPABILITY FORMATTING
  // ============================================

  function formatNumber(value, fallback = "--") {
    const normalized = normalizeCapabilityNumber(value);

    return normalized === null ? fallback : normalized.toLocaleString();
  }

  function formatExpertise(value) {
    const text = String(value || "").trim();

    if (!text) {
      return "Not available";
    }

    return text
      .split(/\s+/)
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
      .join(" ");
  }

  // ============================================
  // BADGE GENERATOR
  // ============================================

  function createBadge(options = {}) {
    const {
      plan = getCurrentPlan(),

      compact = false,

      showIcon = true,

      showLabel = true,

      theme = "auto",

      locked = false,
    } = options;

    if (locked) {
      return createLockedBadge({
        compact,
        theme,
      });
    }

    const tier = getCapabilities(plan);

    const badge = document.createElement("span");

    badge.className = [
      "buddies-intelligence-badge",

      `buddies-intelligence-${tier.className}`,

      compact ? "buddies-intelligence-compact" : "",
    ]
      .filter(Boolean)
      .join(" ");

    badge.dataset.intelligencePlan = tier.plan;

    badge.dataset.intelligenceTheme = normalizeTheme(theme);

    badge.title = tier.description;

    badge.setAttribute("aria-label", `${tier.name} Intelligence`);

    if (showIcon) {
      const icon = document.createElement("span");

      icon.className = "buddies-intelligence-icon";

      icon.textContent = tier.icon;

      icon.setAttribute("aria-hidden", "true");

      badge.appendChild(icon);
    }

    const label = document.createElement("span");

    label.className = "buddies-intelligence-label";

    label.textContent = showLabel ? `${tier.name} Intelligence` : tier.name;

    badge.appendChild(label);

    return badge;
  }

  // ============================================
  // LOCKED COMPANION BADGE
  // ============================================

  function createLockedBadge(options = {}) {
    const {
      compact = false,

      theme = "auto",
    } = options;

    const badge = document.createElement("span");

    badge.className = [
      "buddies-intelligence-badge",

      "buddies-intelligence-locked",

      compact ? "buddies-intelligence-compact" : "",
    ]
      .filter(Boolean)
      .join(" ");

    badge.dataset.intelligenceLocked = "true";

    badge.dataset.intelligenceTheme = normalizeTheme(theme);

    badge.title =
      "This companion is unavailable under your current subscription.";

    badge.setAttribute("aria-label", "Companion Locked");

    const icon = document.createElement("span");

    icon.className = "buddies-intelligence-icon";

    icon.textContent = "🔒";

    icon.setAttribute("aria-hidden", "true");

    const label = document.createElement("span");

    label.className = "buddies-intelligence-label";

    label.textContent = "Companion Locked";

    badge.append(icon, label);

    return badge;
  }

  // ============================================
  // BADGE RENDERING
  // ============================================

  function resolveElement(target) {
    if (typeof target === "string") {
      try {
        return document.querySelector(target);
      } catch {
        return null;
      }
    }

    return target instanceof Element ? target : null;
  }

  function renderBadge(target, options = {}) {
    const container = resolveElement(target);

    if (!container) {
      return false;
    }

    container.replaceChildren();

    const requiresAuthentication = options.requireAuthentication !== false;

    if (requiresAuthentication && !isAuthenticated()) {
      return false;
    }

    container.appendChild(createBadge(options));

    return true;
  }

  // ============================================
  // AUTOMATIC HTML BADGES
  // ============================================

  function renderAllBadges(root = document) {
    const selector = "[data-buddies-intelligence]";

    if (!root || typeof root.querySelectorAll !== "function") {
      return 0;
    }

    const containers = [...root.querySelectorAll(selector)];

    if (root instanceof Element && root.matches(selector)) {
      containers.unshift(root);
    }

    let rendered = 0;

    containers.forEach((container) => {
      const configuredPlan = container.dataset.buddiesIntelligence;

      const currentPlan = configuredPlan === "" || configuredPlan === "current";

      const locked = configuredPlan === "locked";

      const plan =
        currentPlan || locked
          ? getCurrentPlan()
          : normalizePlan(configuredPlan);

      const success = renderBadge(container, {
        plan,

        locked,

        compact: container.dataset.compact === "true",

        showIcon: container.dataset.showIcon !== "false",

        showLabel: container.dataset.showLabel !== "false",

        theme: container.dataset.theme || "auto",

        requireAuthentication: currentPlan || locked,
      });

      if (success) {
        rendered++;
      }
    });

    return rendered;
  }

  // ============================================
  // CAPABILITY CARD
  // ============================================

  function createCapabilityCard(plan = getCurrentPlan(), options = {}) {
    const {
      theme = "auto",

      showBadge = true,

      showTagline = true,

      showDescription = true,

      showResponseTokens = false,
    } = options;

    const tier = getCapabilities(plan);

    const card = document.createElement("div");

    card.className = [
      "buddies-intelligence-card",

      `buddies-intelligence-card-${tier.className}`,
    ].join(" ");

    card.dataset.intelligencePlan = tier.plan;

    card.dataset.intelligenceTheme = normalizeTheme(theme);

    // Decorative visual accent.

    const accent = document.createElement("div");

    accent.className = "buddies-intelligence-card-accent";

    accent.setAttribute("aria-hidden", "true");

    card.appendChild(accent);

    if (showBadge) {
      card.appendChild(
        createBadge({
          plan,
          theme,
        }),
      );
    }

    if (showTagline) {
      const tagline = document.createElement("h3");

      tagline.className = "buddies-intelligence-tagline";

      tagline.textContent = tier.tagline;

      card.appendChild(tagline);
    }

    if (showDescription) {
      const description = document.createElement("p");

      description.className = "buddies-intelligence-description";

      description.textContent = tier.description;

      card.appendChild(description);
    }

    const capabilities = document.createElement("div");

    capabilities.className = "buddies-intelligence-capabilities";

    const items = [
      {
        label: "Expertise",

        value: formatExpertise(tier.expertise),
      },

      {
        label: "Conversation context",

        value:
          tier.historyLimit === null
            ? "Not available"
            : `${formatNumber(tier.historyLimit)} messages`,
      },

      {
        label: "Relevant memories",

        value:
          tier.memoryLimit === null
            ? "Not available"
            : `Up to ${formatNumber(tier.memoryLimit)}`,
      },
    ];

    if (showResponseTokens) {
      items.push({
        label: "Maximum response tokens",

        value: formatNumber(tier.maxResponseTokens, "Not available"),
      });
    }

    items.forEach((item) => {
      const row = document.createElement("div");

      row.className = "buddies-intelligence-capability";

      const label = document.createElement("span");

      label.textContent = item.label;

      const value = document.createElement("strong");

      value.textContent = String(item.value);

      row.append(label, value);

      capabilities.appendChild(row);
    });

    card.appendChild(capabilities);

    return card;
  }

  function renderCapabilityCard(target, plan = getCurrentPlan(), options = {}) {
    const container = resolveElement(target);

    if (!container) {
      return false;
    }

    container.replaceChildren();

    if (options.requireAuthentication === true && !isAuthenticated()) {
      return false;
    }

    container.appendChild(createCapabilityCard(plan, options));

    return true;
  }

  // ============================================
  // COMPANION INTELLIGENCE BADGE
  // ============================================

  function createCompanionBadge(companion, options = {}) {
    const engine = getFeatureAccess();

    if (!engine || !isAuthenticated()) {
      return null;
    }

    const accessible = engine.canAccessCompanion(companion);

    return createBadge({
      ...options,

      plan: getCurrentPlan(),

      locked: !accessible,
    });
  }

  function renderCompanionBadge(target, companion, options = {}) {
    const container = resolveElement(target);

    if (!container) {
      return false;
    }

    container.replaceChildren();

    const badge = createCompanionBadge(companion, options);

    if (!badge) {
      return false;
    }

    container.appendChild(badge);

    return true;
  }

  // ============================================
  // AUTOMATIC SUBSCRIPTION UPDATES
  // ============================================

  function refresh() {
    return renderAllBadges();
  }

  window.addEventListener("buddies:subscription-changed", refresh);

  window.addEventListener("buddies:dashboard-loaded", refresh);

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", refresh, { once: true });
  } else {
    refresh();
  }

  // ============================================
  // PUBLIC INTELLIGENCE DISPLAY API
  // ============================================

  window.BuddiesIntelligenceDisplay = Object.freeze({
    version: "2.0",

    isAuthenticated,

    normalizePlan,

    getCurrentPlan,

    getTier,

    getAllTiers,

    getCapabilities,

    getIntelligenceProfile,

    getUpgradeRecommendation,

    formatNumber,

    formatExpertise,

    createBadge,

    createLockedBadge,

    renderBadge,

    renderAllBadges,

    createCapabilityCard,

    renderCapabilityCard,

    createCompanionBadge,

    renderCompanionBadge,

    refresh,
  });

  console.info("Buddies Intelligence Display Engine 2.0 loaded.");
})();
