(function () {
    "use strict";

    const $ = id => document.getElementById(id);

    const dialog = $("buddiesGoalsDialog");

    if (!dialog) return;

    const API = (
        ["localhost", "127.0.0.1"].includes(
            window.location.hostname
        )
        ? "http://127.0.0.1:8000/api/accounts/"
        : "https://buddies-6c8q.onrender.com/api/accounts/"
    );

    const state = {
        goals: [],
        selectedGoal: null,
        preferences: null,
        userId: null,
        version: 0,
        busy: false,
        csrfToken: null
    };

    function authenticatedUser() {
        const access = window.BuddiesFeatureAccess;

        if (!access) return null;

        const subscription = access.getSubscriptionState();

        if (!subscription.authenticated) return null;

        if (
            typeof currentUser === "undefined" ||
            !currentUser ||
            !currentUser.id
        ) {
            return null;
        }

        return currentUser;
    }

    function message(text = "", error = false) {
        const element = $("goalsMessage");

        element.textContent = text;
        element.classList.toggle("error", error);
    }

    function assertSession(version) {
        const user = authenticatedUser();

        if (
            !user ||
            user.id !== state.userId ||
            version !== state.version
        ) {
            throw new Error("Your session has changed.");
        }
    }

    async function csrf(version) {
        assertSession(version);

        if (state.csrfToken) {
            return state.csrfToken;
        }

        const response = await fetch(API + "csrf/", {
            credentials: "include",
            cache: "no-store"
        });

        assertSession(version);

        if (!response.ok) {
            throw new Error("Unable to secure your request.");
        }

        const data = await response.json();

        assertSession(version);

        state.csrfToken =
            data.csrfToken || data.csrf_token;

        if (!state.csrfToken) {
            throw new Error("Missing security token.");
        }

        return state.csrfToken;
    }

    async function request(endpoint = "", data = null) {
        const version = state.version;

        assertSession(version);

        const options = {
            method: data === null ? "GET" : "POST",
            credentials: "include",
            cache: "no-store",
            headers: {
                "Accept": "application/json"
            }
        };

        if (data !== null) {
            options.headers["Content-Type"] =
                "application/json";

            options.headers["X-CSRFToken"] =
                await csrf(version);

            options.body = JSON.stringify(data);
        }

        assertSession(version);

        const response = await fetch(
            API + "goals/" + endpoint,
            options
        );

        assertSession(version);

        if (response.status === 401) {
            reset();

            if (
                typeof clearDashboardSubscription ===
                "function"
            ) {
                clearDashboardSubscription();
            }

            throw new Error("Please sign in again.");
        }

        const result = await response.json().catch(
            () => ({})
        );

        assertSession(version);

        if (!response.ok || result.success === false) {
            throw new Error(
                result.error ||
                result.message ||
                "Unable to complete your request."
            );
        }

        return result;
    }

    function element(tag, className, text) {
        const node = document.createElement(tag);

        if (className) node.className = className;

        if (text !== undefined) {
            node.textContent = String(text);
        }

        return node;
    }

    function button(text, className, action) {
        const node = element(
            "button",
            className,
            text
        );

        node.type = "button";

        node.addEventListener("click", action);

        return node;
    }

    function updateControls() {
        const disabled =
            state.busy || !authenticatedUser();

        dialog.querySelectorAll(
            "button, input, textarea, select"
        ).forEach(control => {
            if (control.id !== "goalsCloseBtn") {
                control.disabled = disabled;
            }
        });

        if (!state.preferences) {
            $("goalAutomaticTracking").disabled = true;
            $("goalContextualFollowups").disabled = true;
        }

        const selected = state.goals.find(
            goal => goal.id === state.selectedGoal
        );

        $("goalProgressForm").hidden =
            !selected || selected.status !== "active";
    }

    async function run(action) {
        if (state.busy) return;

        const version = state.version;

        state.busy = true;

        message();
        updateControls();

        try {
            await action();
        } catch (error) {
            if (version === state.version) {
                message(error.message, true);
            }
        } finally {
            if (version === state.version) {
                state.busy = false;
                updateControls();
            }
        }
    }

    function renderOverview() {
        const count = status =>
            state.goals.filter(
                goal => goal.status === status
            ).length;

        $("goalsActiveCount").textContent =
            count("active");

        $("goalsCompletedCount").textContent =
            count("completed");

        $("goalsPausedCount").textContent =
            count("paused");
    }

    function renderGoals() {
        const list = $("goalsList");

        list.replaceChildren();

        const filter = $("goalsStatusFilter").value;

        const goals = state.goals.filter(goal =>
            filter === "all" || goal.status === filter
        );

        if (!goals.length) {
            list.appendChild(
                element(
                    "p",
                    "goals-empty",
                    filter === "all"
                        ? "Your journey starts with a goal."
                        : "No goals with this status."
                )
            );

            return;
        }

        goals.forEach(goal => {
            const card = element("article", "goal-card");

            const status = [
                "active",
                "completed",
                "paused",
                "abandoned"
            ].includes(goal.status)
                ? goal.status
                : "unknown";

            card.appendChild(
                element(
                    "span",
                    "goal-status goal-status-" + status,
                    status
                )
            );

            card.appendChild(
                element("h3", "", goal.title)
            );

            if (goal.description) {
                card.appendChild(
                    element("p", "", goal.description)
                );
            }

            const actions = element(
                "div",
                "goal-actions"
            );

            actions.appendChild(
                button(
                    "View progress",
                    "goals-secondary",
                    () => run(() => loadDetail(goal.id))
                )
            );

            const transitions = {
                active: [
                    ["Pause", "paused"],
                    ["Complete", "completed"],
                    ["Abandon", "abandoned"]
                ],
                paused: [
                    ["Resume", "active"],
                    ["Complete", "completed"],
                    ["Abandon", "abandoned"]
                ],
                abandoned: [
                    ["Resume", "active"]
                ],
                completed: []
            };

            (transitions[status] || []).forEach(
                ([label, nextStatus]) => {
                    actions.appendChild(
                        button(
                            label,
                            "goals-secondary",
                            () => changeStatus(
                                goal.id,
                                nextStatus
                            )
                        )
                    );
                }
            );

            actions.appendChild(
                button(
                    "Delete",
                    "goals-danger",
                    () => deleteGoal(goal.id)
                )
            );

            card.appendChild(actions);

            list.appendChild(card);
        });
    }

    async function loadGoals() {
        const result = await request();

        state.goals = Array.isArray(result.goals)
            ? result.goals
            : [];

        renderOverview();
        renderGoals();
    }

    function renderPreferences() {
        $("goalAutomaticTracking").checked =
            state.preferences?.automaticTracking === true;

        $("goalContextualFollowups").checked =
            state.preferences?.contextualFollowups === true;
    }

    async function loadPreferences() {
        const result = await request("preferences/");

        state.preferences = result.preferences;

        renderPreferences();
    }

    function closeDetail() {
        state.selectedGoal = null;

        $("goalDetailPanel").hidden = true;

        $("goalDetailTitle").textContent =
            "Goal progress";

        $("goalDetailDescription").textContent = "";

        $("goalProgressList").replaceChildren();

        $("goalProgressForm").reset();
    }

    async function loadDetail(goalId) {
        const result = await request(goalId + "/");

        const goal = result.goal;

        if (!goal || goal.id !== goalId) {
            throw new Error("Goal unavailable.");
        }

        state.selectedGoal = goal.id;

        $("goalDetailTitle").textContent = goal.title;

        $("goalDetailDescription").textContent =
            goal.description || "";

        $("goalProgressForm").reset();

        $("goalProgressForm").hidden =
            goal.status !== "active";

        const list = $("goalProgressList");

        list.replaceChildren();

        const progress = Array.isArray(goal.progress)
            ? goal.progress
            : [];

        if (!progress.length) {
            list.appendChild(
                element(
                    "p",
                    "goals-empty",
                    "No progress recorded yet."
                )
            );
        }

        progress.forEach(update => {
            const item = element(
                "article",
                "goal-progress-item"
            );

            item.appendChild(
                element("p", "", update.content)
            );

            const date = new Date(update.createdAt);

            if (!Number.isNaN(date.getTime())) {
                const time = element(
                    "time",
                    "",
                    date.toLocaleString()
                );

                time.dateTime = date.toISOString();

                item.appendChild(time);
            }

            list.appendChild(item);
        });

        $("goalDetailPanel").hidden = false;

        $("goalDetailPanel").scrollIntoView({
            block: "nearest"
        });
    }

    function changeStatus(goalId, status) {
        if (
            ["completed", "abandoned"].includes(status) &&
            !window.confirm(
                "Mark this goal as " + status + "?"
            )
        ) return;

        run(async () => {
            await request(
                goalId + "/status/",
                { status }
            );

            await loadGoals();

            if (state.selectedGoal === goalId) {
                await loadDetail(goalId);
            }

            message("Goal status updated.");
        });
    }

    function deleteGoal(goalId) {
        if (!window.confirm(
            "Delete this goal and its progress history?"
        )) return;

        run(async () => {
            await request(goalId + "/delete/", {});

            if (state.selectedGoal === goalId) {
                closeDetail();
            }

            await loadGoals();

            message("Goal deleted.");
        });
    }

    function updatePreference(key, value) {
        if (state.busy || !state.preferences) {
            renderPreferences();
            return;
        }

        run(async () => {
            try {
                const result = await request(
                    "preferences/",
                    { [key]: value }
                );

                state.preferences = result.preferences;

                message("Privacy preferences updated.");
            } finally {
                renderPreferences();
            }
        });
    }

    function reset() {
        state.version += 1;
        state.goals = [];
        state.preferences = null;
        state.selectedGoal = null;
        state.userId = null;
        state.csrfToken = null;
        state.busy = false;

        $("goalCreateForm").reset();

        closeDetail();
        renderPreferences();
        renderOverview();
        renderGoals();

        message();

        if (dialog.open) dialog.close();

        updateControls();
    }

    async function openGoals(event) {
        event?.preventDefault();

        const user = authenticatedUser();

        if (!user) {
            window.alert("Please sign in to manage goals.");
            return;
        }

        if (dialog.open) return;

        reset();

        state.userId = user.id;

        dialog.showModal();

        await run(async () => {
            await loadGoals();
            await loadPreferences();
        });
    }

    $("goalsNav").addEventListener(
        "click",
        openGoals
    );

    $("goalsCloseBtn").addEventListener(
        "click",
        reset
    );

    dialog.addEventListener("cancel", event => {
        event.preventDefault();
        reset();
    });

    $("goalDetailClose").addEventListener(
        "click",
        closeDetail
    );

    $("goalsStatusFilter").addEventListener(
        "change",
        renderGoals
    );

    $("goalCreateForm").addEventListener(
        "submit",
        event => {
            event.preventDefault();

            run(async () => {
                const title =
                    $("goalTitleInput").value.trim();

                const description =
                    $("goalDescriptionInput").value.trim();

                if (!title) {
                    throw new Error("Enter a goal title.");
                }

                await request("", {
                    title,
                    description
                });

                event.target.reset();

                await loadGoals();

                message("Goal saved.");
            });
        }
    );

    $("goalProgressForm").addEventListener(
        "submit",
        event => {
            event.preventDefault();

            run(async () => {
                const goalId = state.selectedGoal;

                const content =
                    $("goalProgressInput").value.trim();

                if (!goalId || !content) {
                    throw new Error(
                        "Enter a progress update."
                    );
                }

                await request(
                    goalId + "/progress/",
                    { content }
                );

                await loadGoals();
                await loadDetail(goalId);

                message("Progress recorded.");
            });
        }
    );

    $("goalAutomaticTracking").addEventListener(
        "change",
        event => updatePreference(
            "automaticTracking",
            event.target.checked
        )
    );

    $("goalContextualFollowups").addEventListener(
        "change",
        event => updatePreference(
            "contextualFollowups",
            event.target.checked
        )
    );

    $("goalsClearBtn").addEventListener(
        "click",
        () => {
            if (!window.confirm(
                "Permanently delete all goals and progress?"
            )) return;

            run(async () => {
                await request(
                    "clear/",
                    { confirm: true }
                );

                closeDetail();

                await loadGoals();

                message("All saved goals deleted.");
            });
        }
    );

    function handleSessionChange() {
        const user = authenticatedUser();

        if (
            !user ||
            (
                state.userId !== null &&
                user.id !== state.userId
            )
        ) {
            reset();
        }
    }

    window.addEventListener(
        "buddies:subscription-changed",
        handleSessionChange
    );

    window.addEventListener(
        "buddies:dashboard-loaded",
        handleSessionChange
    );

    window.BuddiesGoals = Object.freeze({
        open: openGoals,
        close: reset,
        refresh: () => run(async () => {
            await loadGoals();
            await loadPreferences();
        })
    });

    updateControls();

})();
