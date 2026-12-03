// ==========================================
// BUDDIES - CHAT SYSTEM WITH SAVED HISTORY
// ==========================================

// 1. COMPANION INFORMATION

const companionName =
  sessionStorage.getItem("companionCustomName") || "Your Buddy";

const companionPersonality = JSON.parse(
  sessionStorage.getItem("companionPersonality") || "[]",
);

const communicationStyle =
  sessionStorage.getItem("communicationStyle") || "Casual and natural";

const customInstructions = sessionStorage.getItem("customInstructions") || "";

let selectedCompanions = [];

try {
  selectedCompanions = JSON.parse(
    sessionStorage.getItem("selectedCompanions") || "[]",
  );
} catch (error) {
  selectedCompanions = [];
}

let companionType = selectedCompanions[0] || "Friend";

if (typeof companionType === "object" && companionType !== null) {
  companionType =
    companionType.name || companionType.type || companionType.title || "Friend";
}

// 2. COMPANION IMAGES

const companionImages = {
  "male friend": "../SIGN  UP 3/Img/male-friend.jpg",
  "female friend": "../SIGN  UP 3/Img/female-friend.jpg",
  "mother figure": "../SIGN  UP 3/Img/mother.jpg",
  "father figure": "../SIGN  UP 3/Img/father.jpg",
  guardian: "../SIGN  UP 3/Img/guardian.png",
  grandparent: "../SIGN  UP 3/Img/grandparent.jpg",
  "financial coach": "../SIGN  UP 3/Img/financial.jpg",
  motivator: "../SIGN  UP 3/Img/motivator.jpg",
  "ai assistant": "../SIGN  UP 3/Img/ai-robot.png",
  "custom ai": "../SIGN  UP 3/Img/custom-ai.png",
};

function getCompanionImage() {
  return (
    companionImages[String(companionType).toLowerCase()] ||
    "../SIGN  UP 3/Img/male-friend.jpg"
  );
}

// 3. DISPLAY COMPANION DETAILS

const companionImage = getCompanionImage();

["companionImage", "headerImage", "welcomeImage"].forEach((id) => {
  const element = document.getElementById(id);

  if (element) {
    element.src = companionImage;
  }
});

["companionName", "headerName", "welcomeName"].forEach((id) => {
  const element = document.getElementById(id);

  if (element) {
    element.textContent = companionName;
  }
});

const typeElement = document.getElementById("companionType");

if (typeElement) {
  typeElement.textContent = companionType;
}

// ==========================================
// 4. CONVERSATION STORAGE
// ==========================================

const STORAGE_KEY = "buddiesConversations";
const ACTIVE_CHAT_KEY = "buddiesActiveConversation";

let conversations = [];

try {
  conversations = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");

  if (!Array.isArray(conversations)) {
    conversations = [];
  }
} catch (error) {
  conversations = [];
}

// Generate a unique conversation ID

function generateConversationId() {
  return Date.now().toString() + Math.random().toString(36).substring(2, 9);
}

// Get the active conversation

let activeConversationId = localStorage.getItem(ACTIVE_CHAT_KEY);

let activeConversation = conversations.find(
  (conversation) => conversation.id === activeConversationId,
);

// Create a new conversation if none exists

if (!activeConversation) {
  activeConversation = {
    id: generateConversationId(),
    title: "New Conversation",
    messages: [],
    updatedAt: new Date().toISOString(),
  };

  conversations.push(activeConversation);

  activeConversationId = activeConversation.id;
}

// Save conversations to localStorage

function saveConversations() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));

    localStorage.setItem(ACTIVE_CHAT_KEY, activeConversationId);
  } catch (error) {
    console.error("Could not save conversations:", error);
  }
}

// Get current conversation messages

let conversationHistory = activeConversation.messages;

// ==========================================
// 5. RESTORE PREVIOUS MESSAGES
// ==========================================

function restoreConversation() {
  const messagesContainer = document.getElementById("messages");

  if (!messagesContainer) return;

  // Remove the welcome screen if there are saved messages

  if (conversationHistory.length > 0) {
    const welcome = messagesContainer.querySelector(".welcome-message");

    if (welcome) {
      welcome.remove();
    }
  }

  // Display saved messages

  conversationHistory.forEach((message) => {
    addMessage(message.text, message.sender);
  });
}

// ==========================================
// 6. LANGUAGE DETECTION
// ==========================================

function detectLanguage(message) {
  const text = message.toLowerCase();

  const pidginWords = [
    "wetin",
    "dey",
    "abi",
    "wahala",
    "abeg",
    "una",
    "sef",
    "no be",
    "how far",
    "shey",
    "oga",
    "gist",
    "make i",
    "e be like",
    "i no sabi",
    "na",
    "chop",
    "oya",
  ];

  return pidginWords.some((word) => text.includes(word)) ? "pidgin" : "english";
}

// ==========================================
// 7. PERSONALITY SETTINGS
// ==========================================

function getPersonality() {
  return companionPersonality.map((item) => String(item).toLowerCase());
}

function getCustomPreferences() {
  const instructions = customInstructions.toLowerCase();

  return {
    funny: instructions.includes("funny"),

    short:
      instructions.includes("short answer") ||
      instructions.includes("keep it short"),

    detailed: instructions.includes("detailed"),

    pidgin: instructions.includes("pidgin"),
  };
}

// ==========================================
// 8. SIMULATED AI RESPONSE
// ==========================================

function generateResponse(userMessage) {
  const message = userMessage.toLowerCase().trim();

  const language = detectLanguage(userMessage);

  const personality = getPersonality();

  const preferences = getCustomPreferences();

  let response = "";

  const previousUserMessages = conversationHistory.filter(
    (item) => item.sender === "user",
  );

  const previousUserMessage =
    previousUserMessages.length > 1
      ? previousUserMessages[previousUserMessages.length - 2].text
      : "";

  // GREETINGS

  if (
    message.includes("hello") ||
    message.includes("hi") ||
    message.includes("hey") ||
    message.includes("how far") ||
    message === "good morning" ||
    message === "good afternoon" ||
    message === "good evening"
  ) {
    response =
      language === "pidgin"
        ? "How far! 😄 How you dey today?"
        : "Hey! 😊 It's nice to hear from you. How are you doing today?";
  }

  // SADNESS
  else if (
    message.includes("sad") ||
    message.includes("unhappy") ||
    message.includes("lonely") ||
    message.includes("cry") ||
    message.includes("bad day")
  ) {
    response =
      language === "pidgin"
        ? "Ah, sorry about that. Wetin happen? You fit tell me what's going on."
        : "I'm sorry you're feeling this way. Do you want to tell me what happened?";
  }

  // HAPPINESS
  else if (
    message.includes("happy") ||
    message.includes("excited") ||
    message.includes("great news") ||
    message.includes("i did it") ||
    message.includes("i passed")
  ) {
    response =
      language === "pidgin"
        ? "Omo! That's wonderful! 😄 Tell me more!"
        : "That's wonderful news! 😄 I'm glad things are going well. Tell me more!";
  }

  // SCHOOL AND STUDY
  else if (
    message.includes("school") ||
    message.includes("study") ||
    message.includes("exam") ||
    message.includes("homework") ||
    message.includes("chemistry") ||
    message.includes("physics") ||
    message.includes("mathematics")
  ) {
    response =
      language === "pidgin"
        ? "No wahala. Which part you dey struggle with? Make we break am down together."
        : "We can work through that together. Which particular topic are you finding difficult?";
  }

  // STRESS
  else if (
    message.includes("stress") ||
    message.includes("tired") ||
    message.includes("overwhelmed") ||
    message.includes("confused")
  ) {
    response =
      language === "pidgin"
        ? "I understand. Sometimes everything fit just feel like too much. Wetin dey worry you most?"
        : "That sounds like a lot to deal with. Let's take it one step at a time. What's troubling you most?";
  }

  // THANK YOU
  else if (
    message.includes("thank you") ||
    message.includes("thanks") ||
    message.includes("thank u")
  ) {
    response =
      language === "pidgin"
        ? "You welcome! Anytime. 😊"
        : "You're very welcome! 😊";
  }

  // GOODBYE
  else if (
    message.includes("bye") ||
    message.includes("goodbye") ||
    message.includes("see you later")
  ) {
    response =
      language === "pidgin"
        ? "No wahala. Take care of yourself! 👋"
        : "Take care! It was nice chatting with you. 👋";
  }

  // FOLLOW-UP QUESTIONS
  else if (
    message.includes("why") ||
    message.includes("how") ||
    message.includes("what do you mean") ||
    message.includes("explain")
  ) {
    response =
      language === "pidgin"
        ? "Make I understand you well. Which part you want make I explain?"
        : "Let me make sure I understand you. Which part would you like me to explain?";
  }

  // CONTEXTUAL RESPONSE
  else if (previousUserMessage !== "") {
    response =
      language === "pidgin"
        ? "I hear you. Tell me more about that. I wan understand better."
        : "I hear you. Can you tell me a little more about that? I'd like to understand better.";
  }

  // DEFAULT RESPONSE
  else {
    response =
      language === "pidgin"
        ? "I dey listen. Tell me more about wetin dey your mind."
        : "I'm listening. Tell me more about what's on your mind.";
  }

  // PERSONALITY ADJUSTMENTS

  if (personality.includes("funny") || preferences.funny) {
    response += " 😄";
  }

  if (personality.includes("motivational")) {
    response +=
      language === "pidgin"
        ? " No give up. One step at a time!"
        : " Remember, you can take things one step at a time. Keep going!";
  }

  if (personality.includes("thoughtful")) {
    response +=
      language === "pidgin"
        ? " I wan hear more about how you feel."
        : " I'd like to understand how this makes you feel.";
  }

  // COMMUNICATION STYLE

  if (communicationStyle === "Friendly and expressive") {
    response += " 😊";
  }

  if (communicationStyle === "Calm and gentle") {
    response = response.replace(/!/g, ".");
  }

  if (communicationStyle === "Short and straightforward" || preferences.short) {
    response = response.split(".")[0];
  }

  if (communicationStyle === "Detailed explanations" || preferences.detailed) {
    response +=
      language === "pidgin"
        ? " You fit tell me more so we fit understand the matter properly."
        : " Feel free to share more details so we can understand the situation better.";
  }

  return response;
}

// ==========================================
// 9. DISPLAY MESSAGES
// ==========================================

function addMessage(text, sender) {
  const messagesContainer = document.getElementById("messages");

  if (!messagesContainer) return;

  // Remove welcome screen when chat begins

  const welcome = messagesContainer.querySelector(".welcome-message");

  if (welcome) {
    welcome.remove();
  }

  const messageElement = document.createElement("div");

  messageElement.classList.add("message", sender);

  const textElement = document.createElement("p");

  textElement.textContent = text;

  messageElement.appendChild(textElement);

  messagesContainer.appendChild(messageElement);

  messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// ==========================================
// 10. TYPING INDICATOR
// ==========================================

function showTypingIndicator() {
  const messagesContainer = document.getElementById("messages");

  if (!messagesContainer) return;

  const typingElement = document.createElement("div");

  typingElement.classList.add("typing-indicator");

  typingElement.id = "typingIndicator";

  typingElement.innerHTML = `
    <span></span>
    <span></span>
    <span></span>
  `;

  messagesContainer.appendChild(typingElement);

  messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function hideTypingIndicator() {
  const typingElement = document.getElementById("typingIndicator");

  if (typingElement) {
    typingElement.remove();
  }
}

// ==========================================
// 11. UPDATE CONVERSATION TITLE
// ==========================================

function updateConversationTitle(userMessage) {
  if (activeConversation.title === "New Conversation") {
    activeConversation.title =
      userMessage.length > 35
        ? userMessage.substring(0, 35) + "..."
        : userMessage;
  }
}

// ==========================================
// 12. SEND AND SAVE MESSAGES
// ==========================================

const messageForm = document.getElementById("messageForm");

const messageInput = document.getElementById("messageInput");

if (messageForm && messageInput) {
  messageForm.addEventListener("submit", function (event) {
    event.preventDefault();

    const userText = messageInput.value.trim();

    if (!userText) return;

    // Display user message

    addMessage(userText, "user");

    // Save user message

    conversationHistory.push({
      sender: "user",
      text: userText,
    });

    updateConversationTitle(userText);

    activeConversation.updatedAt = new Date().toISOString();

    saveConversations();

    // Clear input

    messageInput.value = "";

    // Show typing animation

    showTypingIndicator();

    // Generate companion response

    setTimeout(function () {
      hideTypingIndicator();

      const reply = generateResponse(userText);

      addMessage(reply, "bot");

      // Save companion response

      conversationHistory.push({
        sender: "bot",
        text: reply,
      });

      activeConversation.updatedAt = new Date().toISOString();

      saveConversations();
    }, 1200);
  });
}

// ==========================================
// 13. BACK TO DASHBOARD
// ==========================================

const backDashboard = document.getElementById("backDashboard");

if (backDashboard) {
  backDashboard.addEventListener("click", function () {
    window.location.href = "../DASHBOARD/index.html";
  });
}

// ==========================================
// 14. UPGRADE BUTTON
// ==========================================

const upgradeBtn = document.getElementById("upgradeBtn");

if (upgradeBtn) {
  upgradeBtn.addEventListener("click", function () {
    alert("Premium features are coming soon!");
  });
}

// ==========================================
// 15. MORE OPTIONS BUTTON
// ==========================================

const moreBtn = document.getElementById("moreBtn");

if (moreBtn) {
  moreBtn.addEventListener("click", function () {
    alert("More chat options are coming soon!");
  });
}

// ==========================================
// 16. FEATURE ACCESS CHECK
// ==========================================

if (typeof canUseFeature === "function") {
  console.log("AI Chat access:", canUseFeature("aiChat"));

  console.log("Voice Chat access:", canUseFeature("voiceChat"));
}

// ==========================================
// 17. RESTORE CHAT WHEN PAGE LOADS
// ==========================================

restoreConversation();

// ==========================================
// 18. CONFIRM CHAT IS READY
// ==========================================

console.log("Buddies Chat loaded successfully!");

console.log("Companion:", companionName);

console.log("Saved conversations:", conversations.length);

console.log("Active conversation:", activeConversationId);
