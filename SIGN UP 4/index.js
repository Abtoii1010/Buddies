// ======================================
// BUDDIES SIGNUP
// DJANGO ACCOUNT REGISTRATION
// ======================================

const signupForm = document.getElementById("login");

const emailInput = document.getElementById("inp1");
const passwordInput = document.getElementById("inp2");

const signupButton = document.getElementById("login-btn");

signupForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const email = emailInput.value.trim().toLowerCase();
  const password = passwordInput.value;

  if (!email || !password) {
    alert("Please enter your email and password.");
    return;
  }

  signupButton.disabled = true;
  signupButton.textContent = "Creating Account...";

  try {
    // GET CSRF TOKEN

    const csrfResponse = await fetch(
      "https://buddies-6c8q.onrender.com/api/accounts/csrf/",
      {
        credentials: "include",
      },
    );

    if (!csrfResponse.ok) {
      throw new Error("Could not connect to the server.");
    }

    const csrfToken = document.cookie
      .split("; ")
      .find((row) => row.startsWith("csrftoken="))
      ?.split("=")[1];

    if (!csrfToken) {
      throw new Error("Security token not found.");
    }

    // REGISTER USER

    const response = await fetch(
      "https://buddies-6c8q.onrender.com/api/accounts/register/",
      {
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
      },
    );

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || "Registration failed.");
    }

    // SAVE EMAIL

    sessionStorage.setItem("email", email);

    console.log("BUDDIES ACCOUNT CREATED SUCCESSFULLY");

    // REDIRECT TO GENDER SELECTION

    window.location.assign(
      "https://buddies-theta.vercel.app/SHOW%20SIGNUP/index.html",
    );
  } catch (error) {
    console.error("SIGNUP ERROR:", error);

    alert(error.message);

    signupButton.disabled = false;
    signupButton.textContent = "Sign Up";
  }
});
