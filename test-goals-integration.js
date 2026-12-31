(async function () {
        const results = document.getElementById("results");
        const summary = document.getElementById("summary");
        const frame = document.getElementById("fixture");

        let passed = 0;
        let failed = 0;

        function assert(condition, description) {
          const row = document.createElement("p");

          if (condition) {
            passed++;
            row.className = "pass";
            row.textContent = "PASS: " + description;
          } else {
            failed++;
            row.className = "fail";
            row.textContent = "FAIL: " + description;
          }

          results.appendChild(row);

          summary.textContent =
            passed +
            " passed | " +
            failed +
            " failed | " +
            (passed + failed) +
            " total";
        }

        function delay(ms = 30) {
          return new Promise((resolve) => setTimeout(resolve, ms));
        }

        try {
          const response = await fetch("DASHBOARD/index.html", {
            cache: "no-store",
          });

          if (!response.ok) {
            throw new Error("Cannot load dashboard HTML.");
          }

          const html = await response.text();

          const parsed = new DOMParser().parseFromString(html, "text/html");

          const dialog = parsed.getElementById("buddiesGoalsDialog");

          const nav = parsed.getElementById("goalsNav");

          if (!dialog || !nav) {
            throw new Error("Goals interface not installed.");
          }

          const mockScript = `
            window.currentUser = { id: 1 };

            window.mockAuthenticated = true;
            window.mockPlan = "free";
            window.mockFailure = false;
            window.mockUnauthorized = false;
            window.mockDelay = 0;

            window.mockGoals = [];
            window.mockRequests = [];

            window.mockPreferences = {
                automaticTracking: false,
                contextualFollowups: false
            };

            let nextId = 1;

            window.BuddiesFeatureAccess = {
                getSubscriptionState() {
                    return {
                        authenticated: window.mockAuthenticated,
                        plan: window.mockPlan
                    };
                }
            };

            window.clearDashboardSubscription = function () {
                window.mockAuthenticated = false;
                window.currentUser = null;

                window.dispatchEvent(
                    new Event("buddies:subscription-changed")
                );
            };

            window.confirm = () => true;
            window.alert = () => {};

            window.fetch = async function (url, options = {}) {

                const path = new URL(url).pathname;

                const endpoint = path.split(
                    "/api/accounts/"
                )[1];

                const method = options.method || "GET";

                const data = options.body
                    ? JSON.parse(options.body)
                    : {};

                window.mockRequests.push({
                    endpoint,
                    method,
                    data,
                    headers: options.headers || {},
                    credentials: options.credentials
                });

                if (window.mockDelay) {
                    await new Promise(resolve =>
                        setTimeout(resolve, window.mockDelay)
                    );
                }

                function reply(body, status = 200) {
                    return new Response(
                        JSON.stringify(body),
                        {
                            status,
                            headers: {
                                "Content-Type": "application/json"
                            }
                        }
                    );
                }

                if (
                    !window.mockAuthenticated ||
                    window.mockUnauthorized
                ) {
                    return reply(
                        { error: "Unauthorized" },
                        401
                    );
                }

                if (endpoint === "csrf/") {
                    return reply({
                        csrfToken: "mock-csrf-token"
                    });
                }

                if (window.mockFailure) {
                    return reply(
                        { error: "Simulated server failure" },
                        500
                    );
                }

                if (endpoint === "goals/preferences/") {

                    if (method === "POST") {
                        Object.assign(
                            window.mockPreferences,
                            data
                        );
                    }

                    return reply({
                        success: true,
                        preferences: window.mockPreferences
                    });
                }

                if (endpoint === "goals/clear/") {

                    if (data.confirm !== true) {
                        return reply(
                            { error: "Confirmation required" },
                            400
                        );
                    }

                    window.mockGoals = [];

                    return reply({ success: true });
                }

                if (endpoint === "goals/") {

                    if (method === "GET") {
                        return reply({
                            success: true,
                            goals: window.mockGoals
                        });
                    }

                    const goal = {
                        id: nextId++,
                        title: data.title,
                        description: data.description || "",
                        status: "active",
                        progress: [],
                        createdAt: new Date().toISOString(),
                        updatedAt: new Date().toISOString()
                    };

                    window.mockGoals.push(goal);

                    return reply({
                        success: true,
                        goal
                    }, 201);
                }

                const match = endpoint.match(
                    /^goals\\/(\\d+)\\/(.*)$/
                );

                if (!match) {
                    return reply(
                        { error: "Not found" },
                        404
                    );
                }

                const id = Number(match[1]);
                const action = match[2];

                const goal = window.mockGoals.find(
                    item => item.id === id
                );

                if (!goal) {
                    return reply(
                        { error: "Goal not found" },
                        404
                    );
                }

                if (action === "") {
                    return reply({
                        success: true,
                        goal
                    });
                }

                if (action === "progress/") {

                    goal.progress.unshift({
                        id: Date.now(),
                        content: data.content,
                        createdAt: new Date().toISOString()
                    });

                    return reply({ success: true });
                }

                if (action === "status/") {

                    goal.status = data.status;

                    return reply({ success: true });
                }

                if (action === "delete/") {

                    window.mockGoals =
                        window.mockGoals.filter(
                            item => item.id !== id
                        );

                    return reply({ success: true });
                }

                return reply(
                    { error: "Unknown endpoint" },
                    404
                );
            };
        `;

          const fixture = [
            "<!DOCTYPE html><html><head>",
            '<link rel="stylesheet" href="DASHBOARD/goals.css">',
            "</head><body>",
            nav.outerHTML,
            dialog.outerHTML,
            "<" + "script>",
            mockScript,
            "<" + "/script>",
            "<" + 'script src="DASHBOARD/goals.js">',
            "<" + "/script>",
            "</body></html>",
          ].join("");

          await new Promise((resolve) => {
            frame.onload = resolve;
            frame.srcdoc = fixture;
          });

          const w = frame.contentWindow;
          const d = frame.contentDocument;

          const $ = (id) => d.getElementById(id);

          function submit(id) {
            $(id).dispatchEvent(
              new w.Event("submit", {
                bubbles: true,
                cancelable: true,
              }),
            );
          }

          function change(id, value) {
            const input = $(id);

            if (input.type === "checkbox") {
              input.checked = value;
            } else {
              input.value = value;
            }

            input.dispatchEvent(
              new w.Event("change", {
                bubbles: true,
              }),
            );
          }

          function action(label) {
            const btn = Array.from(
              d.querySelectorAll(".goal-actions button"),
            ).find((node) => node.textContent.trim() === label);

            if (!btn) {
              throw new Error("Missing goal action: " + label);
            }

            btn.click();
          }

          async function createGoal(title, description = "") {
            $("goalTitleInput").value = title;
            $("goalDescriptionInput").value = description;

            submit("goalCreateForm");

            await delay();
          }

          assert(!!w.BuddiesGoals, "Goals controller initialized");

          $("goalsNav").click();
          await delay();

          assert($("buddiesGoalsDialog").open, "Goals dialog opens");

          assert(
            $("goalsActiveCount").textContent === "0",
            "Initial active count is zero",
          );

          assert(
            !$("goalAutomaticTracking").checked,
            "Automatic tracking defaults to off",
          );

          assert(
            !$("goalContextualFollowups").checked,
            "Contextual follow-ups default to off",
          );

          await createGoal("Learn Python", "Build useful applications");

          assert(w.mockGoals.length === 1, "Goal creation sends API request");

          assert(
            $("goalsList").textContent.includes("Learn Python"),
            "Created goal appears in interface",
          );

          assert(
            $("goalsActiveCount").textContent === "1",
            "Active goal count updates",
          );

          assert($("goalTitleInput").value === "", "Creation form resets");

          const createRequest = w.mockRequests.find(
            (item) => item.endpoint === "goals/" && item.method === "POST",
          );

          assert(
            createRequest?.headers["X-CSRFToken"] === "mock-csrf-token",
            "Mutation includes CSRF token",
          );

          assert(
            createRequest?.credentials === "include",
            "Authenticated request includes credentials",
          );

          action("View progress");
          await delay();

          assert(!$("goalDetailPanel").hidden, "Goal details open");

          assert(
            $("goalDetailTitle").textContent === "Learn Python",
            "Correct goal details displayed",
          );

          $("goalProgressInput").value = "Completed Python variables";

          submit("goalProgressForm");
          await delay();

          assert(
            w.mockGoals[0].progress.length === 1,
            "Progress saved through API",
          );

          assert(
            $("goalProgressList").textContent.includes(
              "Completed Python variables",
            ),
            "Progress history displayed",
          );

          action("Pause");
          await delay();

          assert(w.mockGoals[0].status === "paused", "Goal can be paused");

          assert(
            $("goalsPausedCount").textContent === "1",
            "Paused count updates",
          );

          assert(
            $("goalProgressForm").hidden,
            "Paused goal cannot receive manual progress",
          );

          change("goalsStatusFilter", "active");

          assert(
            d.querySelectorAll(".goal-card").length === 0,
            "Status filter excludes paused goals",
          );

          change("goalsStatusFilter", "all");

          action("Resume");
          await delay();

          assert(w.mockGoals[0].status === "active", "Paused goal can resume");

          assert(!$("goalProgressForm").hidden, "Resumed goal allows progress");

          action("Complete");
          await delay();

          assert(
            w.mockGoals[0].status === "completed",
            "Goal can be completed",
          );

          assert(
            $("goalsCompletedCount").textContent === "1",
            "Completed count updates",
          );

          assert(
            $("goalProgressForm").hidden,
            "Completed goal cannot receive progress",
          );

          change("goalAutomaticTracking", true);
          await delay();

          assert(
            w.mockPreferences.automaticTracking === true,
            "Automatic tracking preference saves",
          );

          assert(
            w.mockPreferences.contextualFollowups === false,
            "Privacy preferences remain independent",
          );

          change("goalContextualFollowups", true);
          await delay();

          assert(
            w.mockPreferences.contextualFollowups === true,
            "Contextual follow-up preference saves",
          );

          change("goalAutomaticTracking", false);
          await delay();

          assert(
            w.mockGoals.length === 1,
            "Disabling tracking preserves existing goals",
          );

          w.mockFailure = true;

          change("goalAutomaticTracking", true);
          await delay();

          assert(
            !$("goalAutomaticTracking").checked,
            "Failed preference update restores previous value",
          );

          assert(
            $("goalsMessage").classList.contains("error"),
            "API errors are displayed",
          );

          w.mockFailure = false;

          action("Delete");
          await delay();

          assert(w.mockGoals.length === 0, "Individual goal deletion works");

          assert(
            $("goalDetailPanel").hidden,
            "Deleting selected goal closes its details",
          );

          await createGoal("<img src=x onerror=alert(1)>");

          assert(
            $("goalsList").textContent.includes("<img"),
            "User goal text is displayed literally",
          );

          assert(
            $("goalsList").querySelector("img") === null,
            "Goal rendering prevents HTML injection",
          );

          await createGoal("Build a business");

          $("goalsClearBtn").click();
          await delay();

          assert(w.mockGoals.length === 0, "Clear all goals works");

          assert(
            $("goalsActiveCount").textContent === "0",
            "Clear all resets overview",
          );

          const clearRequest = w.mockRequests.find(
            (item) => item.endpoint === "goals/clear/",
          );

          assert(
            clearRequest?.data.confirm === true,
            "Clear all sends explicit confirmation",
          );

          for (const plan of ["free", "standard", "premium"]) {
            w.BuddiesGoals.close();
            w.mockPlan = plan;

            $("goalsNav").click();
            await delay();

            assert(
              $("buddiesGoalsDialog").open,
              plan + " users can access goals",
            );

            assert(
              !$("goalTitleInput").disabled,
              plan + " users can create goals",
            );
          }

          await createGoal("Private user goal");

          w.mockAuthenticated = false;
          w.currentUser = null;

          w.dispatchEvent(new w.Event("buddies:subscription-changed"));

          assert(
            !$("buddiesGoalsDialog").open,
            "Logout closes Goals Dashboard",
          );

          assert(
            !$("goalsList").textContent.includes("Private user goal"),
            "Logout clears displayed private goal data",
          );

          $("goalsNav").click();
          await delay();

          assert(
            !$("buddiesGoalsDialog").open,
            "Unauthenticated access is rejected",
          );

          w.mockAuthenticated = true;
          w.currentUser = { id: 2 };
          w.mockUnauthorized = true;

          $("goalsNav").click();
          await delay();

          assert(
            !$("buddiesGoalsDialog").open,
            "Server 401 closes Goals Dashboard",
          );

          assert(
            w.mockAuthenticated === false,
            "Server 401 invalidates authentication",
          );

          summary.textContent =
            passed +
            " passed | " +
            failed +
            " failed | " +
            (passed + failed) +
            " total";
        } catch (error) {
          assert(false, error.message);

          console.error(error);
        }
      })();
