// static/js/app.js
// Full client-side logic for EcoTrack: reporting, rewards, prebook, admin prediction + maps

// ------------------ Globals ------------------
let adminMap = null;
let adminRoute = null;
let adminMarkers = [];

let reportMap = null;
let reportMarkers = [];

// ------------------ Google callback (for admin page) ------------------
/**
 * initMap will be called by Google Maps JS if you include callback=initMap in script tag.
 * It initializes the admin map ONLY if #map element exists (admin_predict page).
 */
function initMap() {
  const mapEl = document.getElementById("map");
  if (!mapEl) return;
  if (adminMap) return;
  adminMap = new google.maps.Map(mapEl, {
    center: { lat: 28.6139, lng: 77.2090 },
    zoom: 12,
    gestureHandling: 'greedy'
  });
}

// ------------------ Reporting map (user) ------------------
function initReportMap() {
  const mapEl = document.getElementById("map-report"); // reporting page should use id="map-report"
  if (!mapEl || typeof google === "undefined") return;
  if (reportMap) return;
  reportMap = new google.maps.Map(mapEl, {
    center: { lat: 28.6139, lng: 77.2090 },
    zoom: 12
  });

  reportMap.addListener("click", (e) => {
    const lat = e.latLng.lat();
    const lng = e.latLng.lng();
    placeReportMarker({ lat, lng });
    const coordsEl = document.getElementById("coords");
    if (coordsEl) coordsEl.innerText = `Lat: ${lat.toFixed(6)}, Lng: ${lng.toFixed(6)}`;
  });
}

function placeReportMarker(pos) {
  // clear previous
  reportMarkers.forEach(m => m.setMap(null));
  reportMarkers = [];
  const m = new google.maps.Marker({ position: pos, map: reportMap });
  reportMarkers.push(m);
}

// ------------------ Reporting: GPS capture + form submit ------------------
function enableGpsBtn() {
  const btn = document.getElementById("useGpsBtn");
  if (!btn) return;
  btn.addEventListener("click", () => {
    if (!navigator.geolocation) {
      alert("Geolocation is not supported by your browser.");
      return;
    }
    btn.disabled = true;
    btn.innerText = "Capturing...";
    navigator.geolocation.getCurrentPosition((pos) => {
      const lat = pos.coords.latitude;
      const lng = pos.coords.longitude;
      // init map if present
      initReportMap();
      if (reportMap) {
        reportMap.setCenter({ lat, lng });
        placeReportMarker({ lat, lng });
      }
      const coordsEl = document.getElementById("coords");
      if (coordsEl) coordsEl.innerText = `Lat: ${lat.toFixed(6)}, Lng: ${lng.toFixed(6)}`;
      btn.disabled = false;
      btn.innerText = "Use GPS";
    }, (err) => {
      alert("GPS error: " + err.message);
      btn.disabled = false;
      btn.innerText = "Use GPS";
    }, { enableHighAccuracy: true, timeout: 10000 });
  });
}

function enableReportForm() {
  const form = document.getElementById("reportFormFront");
  if (!form) return;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const userId = document.getElementById("userId")?.value || "anon";
    const notes = document.getElementById("desc")?.value || "";
    // try to get coords from map marker or coords element
    let lat = 0, lng = 0;
    const coordsEl = document.getElementById("coords");
    if (coordsEl && coordsEl.innerText.includes("Lat:")) {
      const parts = coordsEl.innerText.match(/Lat:\s*([0-9.\-]+),\s*Lng:\s*([0-9.\-]+)/);
      if (parts) { lat = Number(parts[1]); lng = Number(parts[2]); }
    }
    const photoInput = document.getElementById("photoInput");
    const formData = new FormData();
    formData.append("user_id", userId);
    formData.append("notes", notes);
    formData.append("lat", lat);
    formData.append("lng", lng);
    if (photoInput && photoInput.files.length) formData.append("photo", photoInput.files[0]);

    try {
      const res = await fetch("/api/report", { method: "POST", body: formData });
      const j = await res.json();
      if (j.success) {
        alert("Report submitted! Points: " + j.points);
        const rr = document.getElementById("recentReports");
        if (rr) rr.innerText = "Report ID: " + j.report.id;
        form.reset();
        // clear markers
        reportMarkers.forEach(m => m.setMap(null));
        reportMarkers = [];
        if (reportMap) reportMap.setCenter({ lat: 28.6139, lng: 77.2090 });
        const coordsEl = document.getElementById("coords");
        if (coordsEl) coordsEl.innerText = "";
      } else {
        alert("Report submission failed.");
      }
    } catch (err) {
      console.error("Report submit error:", err);
      alert("Could not submit report.");
    }
  });
}

// ------------------ Rewards page ------------------
function enableRewards() {
  document.querySelectorAll(".earn-btn").forEach(btn => {
    btn.addEventListener("click", async () => {
      const userId = "anon";
      const action = btn.dataset.action || "generic";
      try {
        const res = await fetch("/api/complete_module", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ user_id: userId, module: action, points: 50 })
        });
        const j = await res.json();
        if (j.success) alert("Points added! New total: " + j.points);
      } catch (err) {
        console.error("Earn points error:", err);
      }
    });
  });
}

// ------------------ Prebook booking (user) ------------------
function enablePrebookForm() {

  const form = document.getElementById("prebookForm");

  if (!form) return;

  form.addEventListener("submit", async (e) => {

    e.preventDefault();

    const payload = {

      contact_name: document.getElementById("contactName").value,
      phone: document.getElementById("phone").value,
      pickup_location: document.getElementById("pickupLocation").value,
      pickup_date: document.getElementById("pickupDate").value,
      time_slot: document.getElementById("timeSlot").value,
      waste_type: document.getElementById("wasteType").value,
      truck_size: document.getElementById("estimatedQty").value,
      special: document.getElementById("special").value

    };

    try {

      const res = await fetch("/api/book_truck", {

        method: "POST",

        headers: {
          "Content-Type": "application/json"
        },

        body: JSON.stringify(payload)

      });

      const j = await res.json();

      if (j.success) {

        alert("Booking Saved Successfully");

        const rb = document.getElementById("recentBookings");

        if (rb) {
          rb.innerText = "Booking Submitted";
        }

        form.reset();

      } else {

        alert("Booking Failed");

      }

    } catch (err) {

      console.error(err);
      alert("Could not complete booking.");

    }

  });

}





// ------------------ Init on load ------------------
window.addEventListener("load", () => {
  // Try to init reporting map (if reporting page present)
  setTimeout(initReportMap, 700);
  enableGpsBtn();
  enableReportForm();

  // Rewards
  enableRewards();

  // Prebook
  enablePrebookForm();

  // Admin prediction
  enableAdminPrediction();

  // If Google loaded and callback didn't run, try to init admin map once more
  setTimeout(() => {
    if (!adminMap && typeof google !== "undefined") initMap();
  }, 1000);
});
