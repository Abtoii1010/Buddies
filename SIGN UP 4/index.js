// GET SAVED INFORMATION

const email = sessionStorage.getItem("email") || "Not provided";

const firstName = sessionStorage.getItem("firstName") || "Not provided";

const lastName = sessionStorage.getItem("lastName") || "Not provided";

const dob = sessionStorage.getItem("dateOfBirth") || "Not provided";

const gender = sessionStorage.getItem("gender") || "Not provided";

// GET SELECTED COMPANIONS SAFELY

let companions = [];

try {
  companions = JSON.parse(sessionStorage.getItem("selectedCompanions") || "[]");
} catch (error) {
  companions = [];
}

// DISPLAY INFORMATION

document.getElementById("email").textContent = email;

document.getElementById("firstName").textContent = firstName;

document.getElementById("lastName").textContent = lastName;

document.getElementById("gender").textContent = gender;

// FORMAT DATE

if (dob !== "Not provided") {
  const date = new Date(dob + "T00:00:00");

  document.getElementById("dob").textContent = date.toLocaleDateString("en-GB");
} else {
  document.getElementById("dob").textContent = dob;
}

// COMPANION DESCRIPTIONS

const companionDescriptions = {
  "Male Friend": "A friendly buddy to chat with.",

  "Female Friend": "A supportive friend who listens.",

  "Mother Figure": "A caring and nurturing companion.",

  "Father Figure": "A supportive and guiding companion.",

  Guardian: "A reassuring and dependable companion.",

  Grandparent: "A patient and thoughtful companion.",

  "Financial Coach": "Learn budgeting and financial literacy.",

  Motivator: "Encouragement for your goals and growth.",

  "AI Assistant": "Your intelligent everyday assistant.",

  "Custom AI": "A companion designed around your preferences.",
};

// COMPANION IMAGES

const companionImages = {
  "Male Friend": "male-friend.jpg",

  "Female Friend": "female-friend.jpg",

  "Mother Figure": "mother.jpg",

  "Father Figure": "father.jpg",

  Guardian: "guardian.png",

  Grandparent: "grandparent.jpg",

  "Financial Coach": "financial.jpg",

  Motivator: "motivator.jpg",

  "AI Assistant": "ai-robot.png",

  "Custom AI": "custom-ai.png",
};

// DISPLAY COMPANION

// DISPLAY COMPANION

const image = document.getElementById("companionImage");

if (companions.length > 0) {
  const selected = companions[0];

  document.getElementById("companionName").textContent = selected;

  document.getElementById("companionDescription").textContent =
    companionDescriptions[selected] || "";

  image.src = "../SIGN  UP 3/Img/" + companionImages[selected];

  image.style.display = "block";
} else {
  image.style.display = "none";
}

// EDIT BUTTONS

document.addEventListener("click", function (event) {
  const editButton = event.target.closest(".edit-btn");

  if (!editButton) return;

  const page = editButton.dataset.page;

  if (page) {
    window.location.href = page;
  }
});

// BACK BUTTON

document.getElementById("backBtn").addEventListener("click", function () {
  window.location.href = "../SIGN  UP 3/index.html";
});
// TERMS CHECKBOX

const terms = document.getElementById("terms");

const createBtn = document.getElementById("createBtn");

terms.addEventListener("change", function () {
  createBtn.disabled = !terms.checked;
});

// CREATE ACCOUNT

// CONTINUE TO PERSONALISATION

createBtn.addEventListener("click", function () {
  if (!terms.checked) {
    alert("Please agree to the Terms of Service and Privacy Policy.");
    return;
  }

  window.location.href = "../SIGNUP 5/index.html";
});
