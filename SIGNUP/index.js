// ==========================================
// BUDDIES - ACCOUNT SIGNUP
// ==========================================

const signupForm = document.getElementById("login");

const emailInput = document.getElementById("inp1");
const passwordInput = document.getElementById("inp2");
const signupButton = document.getElementById("login-btn");

if (!signupForm || !emailInput || !passwordInput || !signupButton) {
  throw new Error("Signup form elements are missing.");
}

// ==========================================
// SUBMIT SIGNUP DETAILS
// ==========================================

signupForm.addEventListener("submit", (event) => {
  event.preventDefault();

  const email = emailInput.value.trim().toLowerCase();
  const password = passwordInput.value;

  if (!email || !password) {
    alert("Please enter your email and password.");
    return;
  }

  if (password.length < 8) {
    alert("Your password must contain at least 8 characters.");
    return;
  }

  // SAVE ACCOUNT INFORMATION

  sessionStorage.setItem("email", email);
  sessionStorage.setItem("password", password);

  // CONTINUE SIGNUP

  signupButton.disabled = true;
  signupButton.textContent = "Continuing...";

  window.location.href = "../SIGNUP 2/index.html";
});
