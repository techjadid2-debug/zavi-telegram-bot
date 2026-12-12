const form = document.getElementById("finder");
const statusEl = document.getElementById("status");
const go = document.getElementById("go");
const demo = document.getElementById("demo");
const rows = document.getElementById("scenes");
const dateText = x => x.toISOString().slice(0, 10);
function fillDemo() {
  const now = new Date();
  const start = new Date(now.getTime()-30*86400000);
  for (const [key, value] of Object.entries({w:72.04,s:40.51,e:72.08,n:40.55,start:dateText(start),end:dateText(now)})) {
    form.elements.namedItem(key).value = value;
  }
}
fillDemo();
demo.addEventListener("click", fillDemo);
form.addEventListener("submit", async e => {
  e.preventDefault();
  const data = new FormData(form);
  const q = new URLSearchParams({
    bbox: ["w","s","e","n"].map(x => data.get(x)).join(","),
    start: data.get("start"), end: data.get("end")
  });
  go.disabled = true; demo.disabled = true;
  rows.replaceChildren();
  statusEl.textContent = "Copernicus katalogi qidirilmoqda…";
  try {
    const response = await fetch("/api/scenes?" + q, {signal: AbortSignal.timeout(35000)});
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || "So‘rov bajarilmadi.");
    if (!body.scenes.length) {
      statusEl.textContent = "Bu hudud va sanalarda kadr topilmadi. Sana oralig‘ini kengaytiring.";
      return;
    }
    const dates = new Set(body.scenes.map(x => x.acquired_utc.slice(0,10)));
    statusEl.textContent = body.scenes.length + " ta kadr, " + dates.size +
      " ta sana. Bulut foizi butun kadrniki, dalaniki emas." +
      (body.area === "quva_demo_not_a_field" ? " Quva sinov hududi." : "");
    for (const scene of body.scenes) {
      const li = document.createElement("li");
      const main = document.createElement("strong");
      const id = document.createElement("span");
      main.textContent = scene.acquired_utc.slice(0,10) + " · " +
        (scene.scene_cloud_percent === null ? "Bulut ulushi noma’lum" : "Bulut " + scene.scene_cloud_percent + "%");
      id.className = "identifier";
      id.textContent = scene.id;
      li.append(main, id);
      rows.append(li);
    }
  } catch (error) {
    statusEl.textContent = error.name === "TimeoutError" ? "Qidiruv vaqti tugadi. Qayta urinib ko‘ring." : error.message;
  } finally {
    go.disabled = false; demo.disabled = false;
  }
});
