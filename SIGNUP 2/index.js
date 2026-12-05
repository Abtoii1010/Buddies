// ==========================================
// BUDDIES - PERSONAL INFORMATION
// ==========================================

const personalForm = document.getElementById("personalForm");

const firstName = document.getElementById("firstname");
const lastName = document.getElementById("lastname");
const dob = document.getElementById("dob");
const gender = document.getElementById("gender");

const backBtn = document.getElementById("backBtn");

// ==========================================
// SET MAXIMUM DATE OF BIRTH
// ==========================================

const today = new Date();

const localToday = [
  today.getFullYear(),
  String(today.getMonth() + 1).padStart(2, "0"),
  String(today.getDate()).padStart(2, "0"),
].join("-");

dob.max = localToday;

// ==========================================
// BACK BUTTON
// ==========================================

backBtn.addEventListener("click", () => {
  window.location.href = "../SIGN UP 1/index.html";
});

// ==========================================
// SUBMIT PERSONAL INFORMATION
// ==========================================

personalForm.addEventListener("submit", (e) => {
  e.preventDefault();

  const first = firstName.value.trim();
  const last = lastName.value.trim();
  const birth = dob.value;
  const selectedGender = gender.value;

  // Check required fields
  if (!first || !last || !birth || !selectedGender) {
    alert("Please complete all fields.");
    return;
  }

  // Check name length
  if (first.length < 2 || last.length < 2) {
    alert("Your first and last names must contain at least 2 characters.");
    return;
  }

  // Check date of birth
  const birthDate = new Date(birth + "T00:00:00");

  if (Number.isNaN(birthDate.getTime()) || birth > localToday) {
    alert("Please enter a valid date of birth.");
    return;
  }

  // Save information
  sessionStorage.setItem("firstName", first);
  sessionStorage.setItem("lastName", last);
  sessionStorage.setItem("dateOfBirth", birth);
  sessionStorage.setItem("gender", selectedGender);

  console.log("Personal information saved successfully.");

  // Continue to next page
  window.location.href = "../SIGN  UP 3/index.html";
});
