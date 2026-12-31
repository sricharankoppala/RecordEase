"use strict";

const byId = id => document.getElementById(id);
const editor = byId("editor");
const form = byId("studentForm");
const removeDialog = byId("confirmDelete");
const rupees = new Intl.NumberFormat("en-IN", {
    style: "currency", currency: "INR", minimumFractionDigits: 0, maximumFractionDigits: 2
});
const paise = amount => Math.round(amount * 100);
const balance = s => paise(s.total_fees) - paise(s.fees_paid);
const endpoint = s => "/api/students/" + encodeURIComponent(s.roll_number);
const subjects = ["math", "science", "english"];
const totalsScope = element("p", "Loading totals…", "totals-scope");
totalsScope.setAttribute("role", "status");
document.querySelector(".metrics").before(totalsScope);
let loadState = "loading";
let students = [];
let visible = [];
let editing = null;
let removing = null;
let generation = 0;
let timer;

function notice(message) {
    clearTimeout(timer);
    byId("toast").textContent = message;
    timer = setTimeout(() => { byId("toast").textContent = ""; }, 3500);
}

async function request(url, options) {
    const response = await fetch(url, options);
    if (!response.headers.get("content-type")?.includes("application/json")) {
        throw new Error("Unexpected response. Refresh the dashboard and try again.");
    }
    const result = await response.json();
    if (!response.ok) {
        if (options?.method && (response.status === 409 || response.status === 404)) loadStudents();
        throw Object.assign(new Error(result.error || "Could not complete the request."), {status: response.status});
    }
    return result;
}

async function loadStudents() {
    const current = ++generation;
    try {
        const data = await request("/api/students");
        if (current !== generation) return;
        loadState = "ready";
        students = data;
        const branch = byId("branchFilter");
        const previous = branch.value;
        const options = [...new Set(students.map(s => s.branch))].sort();
        branch.replaceChildren(new Option("All branches", ""));
        for (const name of options) branch.add(new Option(name, name));
        if (options.includes(previous)) branch.value = previous;
        render();
    } catch (error) {
        if (current !== generation) return;
        loadState = "error";
        students = [];
        render();
    }
}

function element(tag, text, className = "") {
    const node = document.createElement(tag);
    node.textContent = text;
    node.className = className;
    return node;
}

function studentRow(s) {
    const row = document.createElement("tr");
    row.insertCell().append(s.name, element("small", s.roll_number));
    for (const value of [s.branch, s.year, s.cgpa]) row.insertCell().textContent = value;
    const attendance = row.insertCell();
    if (s.attendance == null) {
        attendance.textContent = "—";
    } else {
        attendance.append(element("span", s.attendance + "%", s.attendance < 75 ? "flag low" : "flag"));
    }
    row.insertCell().textContent = rupees.format(balance(s) / 100);
    const actions = row.insertCell();
    for (const [label, action] of [["View", profile], ["Edit", edit], ["Delete", askDelete]]) {
        const button = element("button", label);
        button.setAttribute("aria-label", label + " " + s.name);
        button.onclick = () => action(s);
        actions.append(button);
    }
    return row;
}

function average(key, measured) {
    if (!measured.length) return "—";
    return (measured.reduce((total, s) => total + s[key], 0) / measured.length).toFixed(2);
}

function render() {
    if (loadState !== "ready") {
        visible = [];
        byId("rows").replaceChildren();
        byId("empty").hidden = false;
        byId("empty").textContent = loadState === "error"
            ? "Could not load records. Check the server and choose Refresh."
            : "Loading records…";
        totalsScope.textContent = loadState === "error" ? "Totals unavailable" : "Loading totals…";
        totalsScope.classList.remove("filtered");
        for (const id of ["count", "average", "attendanceAvg", "balance"]) byId(id).textContent = "—";
        byId("attendanceCoverage").textContent = "";
        byId("summary").textContent = "";
        byId("viewMissing").hidden = true;
        byId("export").disabled = true;
        return;
    }
    const query = byId("search").value.toLowerCase().trim();
    const branch = byId("branchFilter").value;
    const status = byId("status").value;
    const matchingStudents = students.filter(s =>
        (!branch || s.branch === branch) &&
        [s.name, s.roll_number].some(value => value.toLowerCase().includes(query))
    );
    const missingAttendance = matchingStudents.filter(s => s.attendance == null);
    visible = status === "missing" ? missingAttendance : matchingStudents.filter(s => {
        if (status === "fees") return balance(s) > 0;
        if (status === "low") return s.attendance != null && s.attendance < 75;
        return true;
    });
    const filters = [];
    if (branch) filters.push("Branch: " + branch);
    if (query) filters.push("Search: “" + byId("search").value.trim() + "”");
    if (status) filters.push(byId("status").selectedOptions[0].textContent);
    if (filters.length) {
        totalsScope.textContent = "Filtered totals · " + visible.length + " of " + students.length
            + " students · " + filters.join(" · ");
    } else {
        totalsScope.textContent = "Totals for all " + students.length + (students.length === 1 ? " student" : " students");
    }
    totalsScope.classList.toggle("filtered", filters.length > 0);
    byId("rows").replaceChildren(...visible.map(studentRow));
    byId("empty").hidden = visible.length > 0;
    byId("empty").textContent = students.length ? "No matches. Try resetting the filters." : "No records yet. Add a student to get started.";
    byId("summary").textContent = "Showing " + visible.length + " of " + students.length + " students";
    byId("export").disabled = !visible.length;
    byId("count").textContent = visible.length;
    byId("average").textContent = average("cgpa", visible);
    const recorded = visible.filter(s => s.attendance != null);
    const attendance = average("attendance", recorded);
    byId("attendanceCoverage").textContent =
        "Recorded for " + recorded.length + " of " + visible.length + (visible.length === 1 ? " student" : " students");
    const viewMissing = byId("viewMissing");
    viewMissing.hidden = !missingAttendance.length || status === "missing";
    viewMissing.textContent = "View " + missingAttendance.length + " missing";
    byId("attendanceAvg").textContent = attendance === "—" ? attendance : attendance + "%";
    byId("balance").textContent = rupees.format(visible.reduce((sum, s) => sum + balance(s), 0) / 100);
}

function profile(s) {
    byId("profileName").textContent = s.name;
    const details = byId("details");
    details.replaceChildren();
    const fields = [
        ["Roll number", s.roll_number], ["Email", s.email], ["Branch", s.branch],
        ["Year", s.year], ["CGPA", s.cgpa],
        ["Attendance", s.attendance == null ? "Unrecorded" : s.attendance + "%"],
        ["Total fees", rupees.format(s.total_fees)], ["Fees paid", rupees.format(s.fees_paid)],
        ["Balance", rupees.format(balance(s) / 100)]
    ];
    for (const [key, value] of Object.entries(s.marks)) {
        fields.push([key[0].toUpperCase() + key.slice(1), value + " / 100"]);
    }
    if (!Object.keys(s.marks).length) fields.push(["Marks", "Unrecorded"]);
    for (const [key, value] of fields) details.append(element("dt", key), element("dd", value));
    byId("profile").showModal();
}

const conflictChoices = element("div", "", "grid");
byId("formError").after(conflictChoices);
let editorSession = 0;

function clearChoices() {
    conflictChoices.replaceChildren();
    for (const field of form.querySelectorAll("input:not([name=roll_number])")) field.readOnly = false;
}

function recordValue(student, field) {
    const values = subjects.includes(field) ? student.marks : student;
    return String(values[field] ?? "");
}

function reconcileEdit(latest) {
    if (latest.version.split(".")[0] !== editing.version.split(".")[0]) {
        byId("formError").textContent = "This student was replaced. Close this form and open the new record.";
        return;
    }
    clearChoices();
    for (const field of form.querySelectorAll("input:not([name=roll_number])")) {
        const original = recordValue(editing, field.name);
        const current = recordValue(latest, field.name);
        const mine = field.value;
        if (current === original) continue;
        if (mine === original || mine === current) {
            field.value = current;
            continue;
        }
        const label = element("label", field.labels[0].textContent.trim());
        const select = document.createElement("select");
        select.required = true;
        select.add(new Option("Choose a value", ""));
        select.add(new Option("Keep current: " + (current || "(empty)"), "current"));
        select.add(new Option("Use my edit: " + (mine || "(empty)"), "mine"));
        field.readOnly = true;
        select.onchange = () => { field.value = select.value === "current" ? current : mine; };
        label.append(select);
        conflictChoices.append(label);
    }
    editing = latest;
    byId("formError").textContent = conflictChoices.childElementCount
        ? "Choose a value for each changed field, then save. Your other edits are still in the form."
        : "The latest changes are in the form. Review your edits and save again.";
    conflictChoices.querySelector("select")?.focus();
}

function edit(student = null) {
    editorSession++;
    clearChoices();
    editing = student;
    form.reset();
    byId("formError").textContent = "";
    byId("formTitle").textContent = editing ? "Edit student" : "Add student";
    form.elements.roll_number.readOnly = !!editing;
    for (const input of form.querySelectorAll("input")) {
        const source = subjects.includes(input.name) ? student?.marks : student;
        input.value = source?.[input.name] ?? "";
    }
    editor.showModal();
    form.elements.namedItem(editing ? "name" : "roll_number").focus();
}

form.onsubmit = async event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    data.attendance = data.attendance || null;
    data.total_fees = data.total_fees || "0";
    data.fees_paid = data.fees_paid || "0";
    data.marks = { ...editing?.marks };
    for (const subject of subjects) {
        if (data[subject] === "") delete data.marks[subject];
        else data.marks[subject] = data[subject];
        delete data[subject];
    }
    if (editing) {
        for (const key of Object.keys(data)) {
            if (key === "marks") {
                const marksChanged = subjects.some(subject =>
                    String(data.marks[subject] ?? "") !== String(editing.marks[subject] ?? ""));
                if (!marksChanged) delete data.marks;
            } else if (String(data[key] ?? "") === String(editing[key] ?? "")) {
                delete data[key];
            }
        }
        data.version = editing.version;
        data.original = editing;
    }
    const session = editorSession;
    const submit = form.querySelector('[type="submit"]');
    submit.disabled = true;
    try {
        const result = await request(editing ? endpoint(editing) : "/api/students", {
            method: editing ? "PUT" : "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
        editor.close();
        notice(result.message);
        await loadStudents();
    } catch (error) {
        if (!editor.open || session !== editorSession) return;
        byId("formError").textContent = error.message;
        if (editing && error.status === 409) {
            try {
                const latest = await request(endpoint(editing));
                if (editor.open && session === editorSession) reconcileEdit(latest);
            } catch (refreshError) {
                if (editor.open && session === editorSession) byId("formError").textContent = refreshError.message;
            }
        }
    } finally {
        submit.disabled = false;
    }
};

function askDelete(s) {
    removing = s;
    byId("deleteMessage").textContent = "Remove " + s.name + " (" + s.roll_number + ") and all their marks? This cannot be undone.";
    byId("deleteError").textContent = "";
    removeDialog.showModal();
}

byId("confirm").onclick = async () => {
    byId("confirm").disabled = true;
    try {
        const url = endpoint(removing) + "?version=" + encodeURIComponent(removing.version);
        const result = await request(url, { method: "DELETE" });
        removeDialog.close();
        notice(result.message);
        await loadStudents();
    } catch (error) {
        byId("deleteError").textContent = error.message;
    } finally {
        byId("confirm").disabled = false;
    }
};

function csvCell(value) {
    // Keep text that resembles a spreadsheet formula literal.
    let text = String(value ?? "");
    if (/^\s*[=+@-]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
}

byId("export").onclick = () => {
    const names = [...new Set(visible.flatMap(s => Object.keys(s.marks)))].sort();
    const header = ["Roll number", "Name", "Branch", "Year", "CGPA", "Email", "Attendance (%)",
                    "Total (INR)", "Paid (INR)", "Balance (INR)", ...names.map(name => "Marks - " + name)];
    const data = visible.map(s => [
        s.roll_number, s.name, s.branch, s.year, s.cgpa, s.email, s.attendance,
        s.total_fees, s.fees_paid, (balance(s) / 100).toFixed(2), ...names.map(name => s.marks[name])
    ]);
    const csv = [header, ...data].map(row => row.map(csvCell).join(",")).join("\r\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }));
    link.download = "recordease-students.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};

for (const button of document.querySelectorAll("[data-dismiss]")) {
    button.onclick = () => button.closest("dialog").close();
}
byId("add").onclick = () => edit();
byId("refresh").onclick = loadStudents;
byId("search").oninput = render;
byId("branchFilter").onchange = render;
byId("status").onchange = render;
byId("viewMissing").onclick = () => {
    byId("status").value = "missing";
    render();
    byId("status").focus();
};
byId("clear").onclick = () => {
    for (const id of ["search", "branchFilter", "status"]) byId(id).value = "";
    render();
};
loadStudents();
