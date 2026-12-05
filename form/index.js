// =====================================
// BUDDIES LOGIN
// DJANGO AUTHENTICATION
// =====================================

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts";
const DASHBOARD_URL = "https://buddies-theta.vercel.app/DASHBOARD/index.html";

const ONBOARDING_URL =
  "https://buddies-theta.vercel.app/SHOW%20SIGNUP/index.html";

// HTML ELEMENTS

const emailInput = document.getElementById("inp1");
const passwordInput = document.getElementById("inp2");
const loginForm = document.getElementById("login");
const loginButton = document.getElementById("login-btn");

// CHECK ELEMENTS

if (!emailInput || !passwordInput || !loginForm || !loginButton) {
  throw new Error("Login form elements are missing.");
}

// =====================================
// GET CSRF TOKEN
// =====================================

async function getCSRFToken() {
  const response = await fetch(`${API_URL}/csrf/`, {
    credentials: "include",
  });

  if (!response.ok) {
    throw new Error("Could not connect to Buddies server.");
  }

  const data = await response.json();

  const csrfToken = data.csrfToken;

  if (!csrfToken) {
    throw new Error("Security token missing. Refresh the page.");
  }

  return csrfToken;
}

// =====================================
// CHECK PROFILE
// =====================================

async function checkProfile() {
  const response = await fetch(`${API_URL}/me/`, {
    method: "GET",
    credentials: "include",
  });

  if (!response.ok) {
    throw new Error("Could not retrieve your profile.");
  }

  const result = await response.json();

  if (!result.success || !result.user) {
    throw new Error("Could not identify your account.");
  }

  const user = result.user;

  const completed = Boolean(
    user.firstName &&
    user.lastName &&
    user.dateOfBirth &&
    user.gender &&
    user.selectedCompanions?.length > 0 &&
    user.companionName &&
    user.companionPersonality?.length > 0 &&
    user.communicationStyle,
  );

  return completed;
}

// =====================================
// LOGIN
// =====================================

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const email = emailInput.value.trim().toLowerCase();
  const password = passwordInput.value;

  if (!email || !password) {
    alert("Please enter your email and password.");
    return;
  }

  loginButton.disabled = true;
  loginButton.textContent = "Logging in...";

  try {
    const csrfToken = await getCSRFToken();

    const response = await fetch(`${API_URL}/login/`, {
      method: "POST",

      credentials: "include",

      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },

      body: JSON.stringify({
        email: email,
        password: password,
      }),
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || "Login failed.");
    }

    sessionStorage.setItem("email", email);

    console.log("LOGIN SUCCESSFUL");

    const completed = await checkProfile();

    console.log("PROFILE COMPLETED:", completed);

    if (completed) {
      loginButton.textContent = "Opening dashboard...";

      window.location.assign(DASHBOARD_URL);
    } else {
      loginButton.textContent = "Continuing setup...";

      window.location.assign(ONBOARDING_URL);
    }
  } catch (error) {
    console.error("LOGIN ERROR:", error);

    alert(error.message);

    loginButton.disabled = false;
    loginButton.textContent = "Login";
  }
});
