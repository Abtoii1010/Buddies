// ==========================================
// BUDDIES - SIGNUP 1
// ACCOUNT INFORMATION
// ==========================================

const signupForm = document.getElementById("login");

const emailInput = document.getElementById("inp1");
const passwordInput = document.getElementById("inp2");
const signupButton = document.getElementById("login-btn");

if (!signupForm || !emailInput || !passwordInput || !signupButton) {
  throw new Error("Signup form elements are missing.");
}

// ==========================================
// SIGNUP SUBMISSION
// ==========================================

signupForm.addEventListener("submit", function (event) {
  event.preventDefault();

  const email = emailInput.value.trim().toLowerCase();
  const password = passwordInput.value;

  // VALIDATION

  if (!email || !password) {
    alert("Please enter your email and password.");
    return;
  }

  if (password.length < 8) {
    alert("Password must contain at least 8 characters.");
    return;
  }

  // CLEAR PREVIOUS SIGNUP DATA

  const keys = [
    "firstName",
    "lastName",
    "dateOfBirth",
    "gender",
    "selectedCompanions",
    "companionCustomName",
    "companionPersonality",
    "communicationStyle",
    "customInstructions",
  ];

  keys.forEach((key) => sessionStorage.removeItem(key));

  // SAVE ACCOUNT DETAILS TEMPORARILY

  sessionStorage.setItem("email", email);
  sessionStorage.setItem("password", password);

  // PREVENT DOUBLE SUBMISSION

  signupButton.disabled = true;
  signupButton.textContent = "Continuing...";

  // NEXT PAGE

  window.location.href = "../SIGNUP 2/index.html";
});
