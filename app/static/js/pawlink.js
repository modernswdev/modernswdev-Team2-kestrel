// AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
// Small page enhancements. Everything still works without them: the server
// rejects blank messages, and times stay in UTC.

// A button with data-needs-text="<textarea id>" stays disabled while that box is empty
document.querySelectorAll("[data-needs-text]").forEach((button) => {
  const box = document.getElementById(button.dataset.needsText);
  if (!box) return;
  const update = () => { button.disabled = box.value.trim() === ""; };
  box.addEventListener("input", update);
  update();
});

// <time class="local-time" datetime="...Z"> shows the reader's local date and time
document.querySelectorAll("time.local-time").forEach((el) => {
  const when = new Date(el.getAttribute("datetime"));
  if (isNaN(when)) return;
  el.textContent = when.toLocaleString(undefined, {
    month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
  });
  el.title = when.toString();
});
