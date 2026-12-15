/* =========================================
   BUDDIES CONFIGURATION
========================================= */

const API_URL = "https://buddies-6c8q.onrender.com/api/accounts";

const DASHBOARD_URL = new URL("../DASHBOARD/index.html", window.location.href)
  .href;

const ONBOARDING_URL = new URL(
  "../SHOW%20SIGNUP/index.html",
  window.location.href,
).href;

/* =========================================
   HTML ELEMENTS
========================================= */

const $ = (id) => document.getElementById(id);

const form = $("form");
const nameInput = $("name");
const emailInput = $("email");
const passwordInput = $("pw");

const nameField = $("nameF");
const submitButton = $("go");
const installButton = $("install-app-btn");

const say = (message) => {
  const messageElement = $("say");

  if (messageElement) {
    messageElement.textContent = message;
  }
};

/* =========================================
   APPLICATION STATE
========================================= */

const state = {
  mode: "login",
  tx: 0,
  ty: 0,
  lx: 0,
  ly: 0,

  smile: 0.45,
  smileT: 0.45,

  open: 1,
  openT: 1,

  raise: 0,
  raiseT: 0,

  bounce: 0,
};

const reducedMotion = window.matchMedia(
  "(prefers-reduced-motion: reduce)",
).matches;

/* =========================================
   LOGIN / SIGNUP SWITCHING
========================================= */

document.querySelectorAll(".tabs button").forEach((button) => {
  button.addEventListener("click", () => {
    state.mode = button.dataset.mode;

    document.querySelectorAll(".tabs button").forEach((tab) => {
      tab.setAttribute("aria-selected", String(tab === button));
    });

    const isSignup = state.mode === "signup";

    nameField.style.display = isSignup ? "block" : "none";

    passwordInput.autocomplete = isSignup ? "new-password" : "current-password";

    submitButton.textContent = isSignup ? "Create account" : "Log in";

    say(isSignup ? "Let's get you set up." : "Hey, welcome back.");

    state.bounce = 0.6;
  });
});

/* =========================================
   THREE.JS COMPANION
   ORIGINAL SHAPE-BASED CHARACTER
========================================= */

function initializeCharacter() {
  if (!window.THREE) {
    $("stage").classList.add("nogl");
    return;
  }

  try {
    const renderer = new THREE.WebGLRenderer({
      canvas: $("c"),
      alpha: true,
      antialias: true,
    });

    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    const scene = new THREE.Scene();

    const camera = new THREE.PerspectiveCamera(35, 1.65, 0.1, 50);

    camera.position.set(0, 0.2, 6.2);

    scene.add(new THREE.AmbientLight(0xffffff, 0.85));

    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.9);

    directionalLight.position.set(2, 3, 4);

    scene.add(directionalLight);

    const material = (color, options = {}) => {
      return new THREE.MeshStandardMaterial({
        color,
        roughness: 0.6,
        ...options,
      });
    };

    const SKIN = 0xffc9a8;

    /* BUDDY BODY */

    const buddy = new THREE.Group();

    buddy.position.y = -0.2;

    scene.add(buddy);

    /* HEAD */

    const head = new THREE.Group();

    buddy.add(head);

    head.add(
      new THREE.Mesh(new THREE.SphereGeometry(1.2, 48, 32), material(SKIN)),
    );

    /* EYES */

    const eyes = [-1, 1].map((side) => {
      const group = new THREE.Group();

      group.position.set(side * 0.42, 0.15, 1.08);

      const white = new THREE.Mesh(
        new THREE.SphereGeometry(0.2, 24, 16),
        material(0xffffff),
      );

      white.scale.z = 0.5;

      group.add(white);

      const pupil = new THREE.Mesh(
        new THREE.SphereGeometry(0.1, 16, 12),
        material(0x1d2240),
      );

      pupil.position.z = 0.07;

      group.add(pupil);

      group.userData.p = pupil;

      head.add(group);

      return group;
    });

    /* MOUTH */

    const mouth = new THREE.Mesh(
      new THREE.TorusGeometry(0.2, 0.035, 8, 24, Math.PI),
      material(0x7a3b3b),
    );

    mouth.rotation.z = Math.PI;

    mouth.position.set(0, -0.2, 1.16);

    head.add(mouth);

    /* CHEEKS */

    [-1, 1].forEach((side) => {
      const cheek = new THREE.Mesh(
        new THREE.SphereGeometry(0.17, 16, 12),
        material(0xff9aa8),
      );

      cheek.scale.set(1, 0.65, 0.35);

      cheek.position.set(side * 0.7, -0.1, 0.93);

      head.add(cheek);
    });

    /* ANTENNA */

    const stem = new THREE.Mesh(
      new THREE.CylinderGeometry(0.03, 0.03, 0.5, 8),
      material(0x2a2340),
    );

    stem.position.y = 1.4;

    head.add(stem);

    const bulb = new THREE.Mesh(
      new THREE.SphereGeometry(0.12, 16, 12),
      material(0x7fe0c3, {
        emissive: 0x7fe0c3,
        emissiveIntensity: 0.6,
      }),
    );

    bulb.position.y = 1.7;

    head.add(bulb);

    /* ARMS */

    const arms = [1, -1].map((side) => {
      const pivot = new THREE.Group();

      pivot.position.set(side * 1.05, -0.5, 0.1);

      const arm = new THREE.Mesh(
        new THREE.CylinderGeometry(0.12, 0.12, 0.9, 16),
        material(SKIN),
      );

      arm.position.y = 0.45;

      const hand = new THREE.Mesh(
        new THREE.SphereGeometry(0.2, 20, 14),
        material(SKIN),
      );

      hand.position.y = 0.95;

      pivot.add(arm, hand);

      buddy.add(pivot);

      return pivot;
    });

    /* RESIZE */

    function resize() {
      const rect = $("stage").getBoundingClientRect();

      if (!rect.width || !rect.height) return;

      renderer.setSize(rect.width, rect.height, false);

      camera.aspect = rect.width / rect.height;

      camera.updateProjectionMatrix();
    }

    window.addEventListener("resize", resize);

    resize();

    /* ANIMATION */

    let nextBlink = 2;

    let previousTime = 0;

    function animate(milliseconds) {
      requestAnimationFrame(animate);

      const time = milliseconds * 0.001;

      const delta = Math.min(0.05, time - previousTime);

      previousTime = time;

      const smoothing = Math.min(1, delta * 8);

      state.lx += (state.tx - state.lx) * smoothing;

      state.ly += (state.ty - state.ly) * smoothing;

      state.smile += (state.smileT - state.smile) * smoothing;

      state.open += (state.openT - state.open) * smoothing;

      state.raise += (state.raiseT - state.raise) * smoothing;

      /* HEAD MOVEMENT */

      head.rotation.y = state.lx * 0.5;

      head.rotation.x = -state.ly * 0.3;

      eyes.forEach((eye) => {
        eye.userData.p.position.set(state.lx * 0.06, state.ly * 0.05, 0.07);
      });

      /* BLINKING */

      let blink = 1;

      const blinkProgress = time - nextBlink;

      if (blinkProgress > 0) {
        if (blinkProgress < 0.15) {
          blink = 1 - Math.sin((blinkProgress / 0.15) * Math.PI);
        } else {
          nextBlink = time + 2 + Math.random() * 3;
        }
      }

      const eyeOpen = Math.max(0.08, Math.min(blink, state.open));

      eyes.forEach((eye) => {
        eye.scale.y = eyeOpen;
      });

      /* SMILE */

      mouth.scale.y = 0.15 + state.smile * 0.85;

      /* BOUNCING */

      state.bounce = Math.max(0, state.bounce - delta * 1.4);

      buddy.position.y =
        -0.2 +
        (reducedMotion ? 0 : Math.sin(time * 2.2) * 0.03) +
        (reducedMotion
          ? 0
          : Math.abs(Math.sin(state.bounce * Math.PI * 3)) *
            state.bounce *
            0.35);

      /* WAVING */

      const wave = reducedMotion ? 0 : Math.sin(time * 9) * 0.35 * state.raise;

      arms[0].rotation.z = -2.84 + 2.24 * state.raise + wave;

      arms[1].rotation.z = 2.84;

      /* ANTENNA */

      bulb.material.emissiveIntensity =
        0.6 + (reducedMotion ? 0 : Math.sin(time * 3) * 0.3);

      renderer.render(scene, camera);
    }

    requestAnimationFrame(animate);
  } catch (error) {
    console.error("Character initialization failed:", error);

    $("stage").classList.add("nogl");
  }
}

initializeCharacter();

/* =========================================
   CHARACTER INTERACTIONS
========================================= */

const clamp = (value) => {
  return Math.max(-1, Math.min(1, value));
};

function lookAt(element) {
  const inputRect = element.getBoundingClientRect();

  const stageRect = $("stage").getBoundingClientRect();

  state.tx = clamp(
    (inputRect.left +
      inputRect.width / 2 -
      (stageRect.left + stageRect.width / 2)) /
      250,
  );

  state.ty = clamp(
    -(
      inputRect.top +
      inputRect.height / 2 -
      (stageRect.top + stageRect.height / 2)
    ) / 300,
  );
}

window.addEventListener("pointermove", (event) => {
  if (document.activeElement && document.activeElement.tagName === "INPUT") {
    return;
  }

  state.tx = clamp((event.clientX / innerWidth - 0.5) * 2);

  state.ty = clamp(-(event.clientY / innerHeight - 0.5) * 2);
});

document.querySelectorAll("input").forEach((input) => {
  input.addEventListener("focus", () => {
    lookAt(input);

    if (input.id === "pw") {
      state.openT = 0.08;

      say("I won't peek.");
    } else {
      state.openT = 1;

      say(
        input.id === "name"
          ? "What should I call you?"
          : "Hi! What's your email?",
      );
    }
  });

  input.addEventListener("blur", () => {
    state.openT = 1;
  });
});

emailInput.addEventListener("input", (event) => {
  const valid = /^\S+@\S+\.\S+$/.test(event.target.value);

  state.smileT = valid ? 1 : 0.45;

  if (valid) {
    say("Nice to meet you.");
  }
});

/* =========================================
   CHARACTER HELLO
========================================= */

function waveHello() {
  state.raiseT = 1;

  setTimeout(() => {
    state.raiseT = 0;
  }, 2300);
}

setTimeout(waveHello, 500);

/* =========================================
   DJANGO CSRF
========================================= */

async function getCSRFToken() {
  const response = await fetch(`${API_URL}/csrf/`, {
    method: "GET",
    credentials: "include",
  });

  const data = await response.json();

  if (!response.ok || !data.csrfToken) {
    throw new Error("Unable to establish a secure connection.");
  }

  return data.csrfToken;
}

/* =========================================
   LOGIN / REGISTRATION REQUEST
========================================= */

async function sendAuthRequest(endpoint, payload) {
  const csrfToken = await getCSRFToken();

  const response = await fetch(`${API_URL}/${endpoint}/`, {
    method: "POST",

    credentials: "include",

    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken,
    },

    body: JSON.stringify(payload),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(
      result.message ||
        result.error ||
        (endpoint === "register"
          ? "Account creation failed."
          : "Login failed."),
    );
  }

  return result;
}

/* =========================================
   CHECK USER PROFILE
========================================= */

async function checkUserProfile() {
  const response = await fetch(`${API_URL}/me/`, {
    method: "GET",
    credentials: "include",
  });

  if (!response.ok) {
    throw new Error("Unable to retrieve your profile.");
  }

  const data = await response.json();

  const user = data.user;

  if (!data.success || !user) {
    throw new Error("Unable to identify your account.");
  }

  return Boolean(
    user.firstName &&
    user.lastName &&
    user.dateOfBirth &&
    user.gender &&
    user.selectedCompanions?.length > 0,
  );
}

/* =========================================
   AUTHENTICATION FORM
========================================= */

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const email = emailInput.value.trim().toLowerCase();

  const password = passwordInput.value;

  const name = nameInput.value.trim();

  if (!email || !password) {
    say("Please complete all required fields.");

    return;
  }

  if (!emailInput.checkValidity()) {
    say("Please enter a valid email address.");

    return;
  }

  if (password.length < 8) {
    say("Your password must be at least 8 characters.");

    return;
  }

  if (state.mode === "signup" && !name) {
    say("Please enter your name.");

    return;
  }

  submitButton.disabled = true;

  submitButton.textContent =
    state.mode === "signup" ? "Creating account..." : "Logging in...";

  state.bounce = 1;

  state.raiseT = 1;

  state.smileT = 1;

  try {
    if (state.mode === "signup") {
      say("Creating your Buddies account...");

      /* REGISTER ACCOUNT */

      await sendAuthRequest("register", {
        email,
        password,
      });

      /* ESTABLISH LOGIN SESSION */

      await sendAuthRequest("login", {
        email,
        password,
      });

      /* SAVE ACCOUNT DETAILS FOR ONBOARDING */

      sessionStorage.setItem("email", email);

      sessionStorage.setItem("signupName", name);

      // Temporary compatibility with your existing signup flow.
      // Remove this password storage once Signup 4 no longer needs it.
      sessionStorage.setItem("password", password);

      say("Your account is ready!");

      /* MOVE TO ONBOARDING */

      window.location.assign(ONBOARDING_URL);
    } else {
      say("Logging you in...");

      await sendAuthRequest("login", {
        email,
        password,
      });

      sessionStorage.setItem("email", email);

      sessionStorage.removeItem("password");

      const profileComplete = await checkUserProfile();

      if (profileComplete) {
        window.location.assign(DASHBOARD_URL);
      } else {
        window.location.assign(ONBOARDING_URL);
      }
    }
  } catch (error) {
    console.error("BUDDIES AUTH ERROR:", error);

    say(error.message);

    submitButton.disabled = false;

    submitButton.textContent =
      state.mode === "signup" ? "Create account" : "Log in";

    state.raiseT = 0;
  }
});

/* =========================================
   BUDDIES PWA INSTALLATION
========================================= */

let deferredInstallPrompt = null;

/* CHECK INSTALLATION STATUS */

function isBuddiesInstalled() {
  return (
    window.matchMedia("(display-mode: standalone)").matches ||
    window.navigator.standalone === true
  );
}

/* INITIAL BUTTON STATE */

if (installButton) {
  installButton.hidden = isBuddiesInstalled();
}

/* REGISTER SERVICE WORKER */

if ("serviceWorker" in navigator) {
  window.addEventListener("load", async () => {
    try {
      const registration = await navigator.serviceWorker.register(
        "/service-worker.js",
        {
          scope: "/",
        },
      );

      console.log("Buddies service worker registered:", registration.scope);
    } catch (error) {
      console.error("Service worker registration failed:", error);
    }
  });
}

/* LISTEN FOR INSTALLATION AVAILABILITY */

window.addEventListener("beforeinstallprompt", (event) => {
  console.log("Buddies installation is available.");

  event.preventDefault();

  deferredInstallPrompt = event;

  if (installButton) {
    installButton.hidden = false;

    installButton.textContent = "Install Buddies";
  }
});

/* INSTALL BUTTON */

if (installButton) {
  installButton.addEventListener("click", async () => {
    /* CHECK IF ALREADY INSTALLED */

    if (isBuddiesInstalled()) {
      installButton.hidden = true;

      return;
    }

    /* NATIVE INSTALLATION PROMPT */

    if (deferredInstallPrompt) {
      deferredInstallPrompt.prompt();

      const result = await deferredInstallPrompt.userChoice;

      console.log("Buddies installation result:", result.outcome);

      deferredInstallPrompt = null;

      if (result.outcome === "accepted") {
        installButton.textContent = "Installing...";
      } else {
        installButton.textContent = "Install Buddies";
      }

      return;
    }

    /* IPHONE INSTALLATION */

    const isIOS = /iphone|ipad|ipod/i.test(window.navigator.userAgent);

    if (isIOS) {
      alert(
        "To install Buddies on your iPhone:\n\n" +
          "1. Open this page in Safari.\n" +
          "2. Tap the Share button.\n" +
          '3. Select "Add to Home Screen".\n' +
          "4. Tap Add.",
      );

      return;
    }

    /* OTHER BROWSERS */

    const isEdge = /edg\//i.test(window.navigator.userAgent);

    alert(
      isEdge
        ? "To install Buddies:\n\n" +
            "1. Click the ⋯ menu in Edge (top right).\n" +
            '2. Choose "Apps" → "Install this site as an app".\n' +
            "3. Click Install."
        : "To install Buddies:\n\n" +
            "1. Click the ⋮ menu in Chrome (top right).\n" +
            '2. Choose "Cast, save and share" → "Install page as app".\n' +
            "3. Click Install.",
    );
  });
}

/* SUCCESSFUL INSTALLATION */

window.addEventListener("appinstalled", () => {
  console.log("Buddies was successfully installed.");

  if (installButton) {
    installButton.hidden = true;
  }
});
