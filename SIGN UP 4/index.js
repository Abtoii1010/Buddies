// ==========================================
// BUDDIES - FINAL SIGNUP REVIEW
// ==========================================

// GET SAVED INFORMATION

const email = sessionStorage.getItem("email") || "";
const firstName = sessionStorage.getItem("firstName") || "";
const lastName = sessionStorage.getItem("lastName") || "";
const dob = sessionStorage.getItem("dateOfBirth") || "";
const gender = sessionStorage.getItem("gender") || "";

let selectedCompanions = [];

try {
  selectedCompanions = JSON.parse(
    sessionStorage.getItem("selectedCompanions") || "[]",
  );
} catch (error) {
  console.error("Could not load companion:", error);
}

// ==========================================
// DISPLAY ACCOUNT INFORMATION
// ==========================================

document.getElementById("email").textContent = email || "Not provided";

// ==========================================
// DISPLAY PERSONAL INFORMATION
// ==========================================

document.getElementById("firstName").textContent = firstName || "Not provided";

document.getElementById("lastName").textContent = lastName || "Not provided";

document.getElementById("dob").textContent = dob || "Not provided";

document.getElementById("gender").textContent = gender || "Not provided";

// ==========================================
// DISPLAY COMPANION
// ==========================================

const companionName = document.getElementById("companionName");
const companionDescription = document.getElementById("companionDescription");
const companionImage = document.getElementById("companionImage");

const companionDetails = {
  "Male Friend": {
    description: "A friendly buddy to chat with.",
    image: "../SIGN%20%20UP%203/Img/male-friend.jpg",
  },

  "Female Friend": {
    description: "A supportive friend who listens.",
    image: "../SIGN%20%20UP%203/Img/female-friend.jpg",
  },

  "Mother Figure": {
    description: "A caring and nurturing companion.",
    image: "../SIGN%20%20UP%203/Img/mother.jpg",
  },

  "Father Figure": {
    description: "A supportive and guiding companion.",
    image: "../SIGN%20%20UP%203/Img/father.jpg",
  },

  Guardian: {
    description: "A reassuring and dependable companion.",
    image: "../SIGN%20%20UP%203/Img/guardian.png",
  },

  Grandparent: {
    description: "A patient and thoughtful companion.",
    image: "../SIGN%20%20UP%203/Img/grandparent.jpg",
  },

  "Financial Coach": {
    description: "Learn budgeting and financial literacy.",
    image: "../SIGN%20%20UP%203/Img/financial.jpg",
  },

  Motivator: {
    description: "Encouragement for your goals and growth.",
    image: "../SIGN%20%20UP%203/Img/motivator.jpg",
  },

  "AI Assistant": {
    description: "Your intelligent everyday assistant.",
    image: "../SIGN%20%20UP%203/Img/ai-robot.png",
  },

  "Custom AI": {
    description: "Create a companion that suits you.",
    image: "../SIGN%20%20UP%203/Img/custom-ai.png",
  },
};

const selectedCompanion = selectedCompanions[0];

if (selectedCompanion && companionDetails[selectedCompanion]) {
  const details = companionDetails[selectedCompanion];

  companionName.textContent = selectedCompanion;
  companionDescription.textContent = details.description;
  companionImage.src = details.image;
} else {
  companionName.textContent = "Not selected";
  companionDescription.textContent = "Your chosen companion will appear here.";
}

// ==========================================
// TERMS CHECKBOX
// ==========================================

const terms = document.getElementById("terms");
const createBtn = document.getElementById("createBtn");

terms.addEventListener("change", () => {
  createBtn.disabled = !terms.checked;
});

// ==========================================
// EDIT BUTTONS
// ==========================================

document.querySelectorAll(".edit-btn").forEach((button) => {
  button.addEventListener("click", () => {
    const page = button.dataset.page;

    if (page) {
      window.location.href = page;
    }
  });
});

// ==========================================
// BACK BUTTON
// ==========================================

document.getElementById("backBtn").addEventListener("click", () => {
  window.location.href = "../SIGN%20%20UP%203/index.html";
});

// ==========================================
// CREATE ACCOUNT
// ==========================================

createBtn.addEventListener("click", () => {
  if (!terms.checked) {
    alert("Please agree to the Terms of Service.");
    return;
  }

  alert("Review completed. Ready for account creation!");
});
