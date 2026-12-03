const signupForm = document.getElementById("login");

const emailInput = document.getElementById("inp1");
const passwordInput = document.getElementById("inp2");

signupForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const email = emailInput.value.trim();
  const password = passwordInput.value;

  if (!email || !password) {
    alert("Please enter your email and password.");
    return;
  }

  try {
    // Get CSRF cookie
    await fetch("http://127.0.0.1:8000/api/accounts/csrf/", {
      credentials: "include",
    });

    const csrfToken = document.cookie
      .split("; ")
      .find((row) => row.startsWith("csrftoken="))
      ?.split("=")[1];

    if (!csrfToken) {
      throw new Error("Could not retrieve security token.");
    }

    // Register account
    const response = await fetch(
      "http://127.0.0.1:8000/api/accounts/register/",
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

    sessionStorage.setItem("email", email);

    alert(result.message);

    window.location.href = "../SHOW SIGNUP/index.html";
  } catch (error) {
    alert(error.message);
    console.error(error);
  }
});
