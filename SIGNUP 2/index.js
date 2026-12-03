const personalForm = document.getElementById("personalForm");

const firstName = document.getElementById("firstname");
const lastName = document.getElementById("lastname");
const dob = document.getElementById("dob");

const backBtn = document.getElementById("backBtn");

// Prevent future dates
dob.max = new Date().toISOString().split("T")[0];

// Continue button
personalForm.addEventListener("submit", (e) => {
  e.preventDefault();

  const first = firstName.value.trim();
  const last = lastName.value.trim();
  const birth = dob.value;

  if (!first || !last || !birth) {
    alert("Please complete all fields.");
    return;
  }

  const birthDate = new Date(birth + "T00:00:00");
  const today = new Date();

  if (birthDate >= today) {
    alert("Please enter a valid date of birth.");
    return;
  }

  sessionStorage.setItem("firstName", first);
  sessionStorage.setItem("lastName", last);
  sessionStorage.setItem("dateOfBirth", birth);

  console.log("Information saved!");
  console.log(sessionStorage.getItem("firstName"));

  window.location.href = "../SIGN  UP 3/index.html";
});
