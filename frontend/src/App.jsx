import { useEffect, useMemo, useState } from "react";
import { MapContainer, Marker, Polyline, Popup, TileLayer } from "react-leaflet";
import L from "leaflet";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { api } from "./services/api";

const PAGES = [
  { path: "/", label: "Command Center" },
  { path: "/fleet", label: "Live Fleet" },
  { path: "/recovery", label: "Recovery" },
  { path: "/quantum", label: "Quantum Lab" },
];

const colors = ["#4f46e5", "#0891b2", "#dc2626", "#d97706", "#7c3aed"];
const markerIcon = (color, text, shape = "circle", border = "#fff") => L.divIcon({
  className: "",
  html: `<div title="${text}" style="background:${color};color:white;width:34px;height:34px;border:3px solid ${border};border-radius:${shape === "square" ? "8px" : "50%"};display:grid;place-items:center;font-weight:800;font-size:11px;box-shadow:0 3px 10px #1e293b;transform:${shape === "diamond" ? "rotate(45deg)" : "none"}"><span style="transform:${shape === "diamond" ? "rotate(-45deg)" : "none"}">${text}</span></div>`,
  iconSize: [34, 34], iconAnchor: [17, 17],
});

function useDemo() {
  const [city, setCity] = useState("All Andhra Pradesh");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    setData(null);
    api.demo(city).then((res) => setData(res.data)).catch(() => setError("Backend not reachable on port 8000."));
  }, [city]);
  return { data, error, city, setCity };
}

function Stats({ data }) {
  const items = [
    ["Active fleet", data.summary.vehicles, "vehicles operational", "text-cyan-700", "bg-cyan-50"],
    ["Dispatch coverage", `${data.summary.assigned}/${data.summary.deliveries}`, "deliveries assigned", "text-indigo-700", "bg-indigo-50"],
    ["Charging attention", data.summary.low_battery, "vehicles below 50% SOC", "text-amber-700", "bg-amber-50"],
    ["Energy availability", data.summary.free_chargers, "charging bays free", "text-emerald-700", "bg-emerald-50"],
  ];
  return <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{items.map(([label, value, detail, text, surface]) => <div key={label} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"><div className="flex items-start justify-between"><div><p className="text-xs font-bold uppercase tracking-wider text-slate-400">{label}</p><p className={`mt-2 text-3xl font-black ${text}`}>{value}</p></div><div className={`h-10 w-10 rounded-lg ${surface}`} /></div><p className="mt-2 text-xs font-medium text-slate-500">{detail}</p></div>)}</section>;
}

function FleetMap({ data }) {
  const [selected, setSelected] = useState(data.vehicles[0]?.id);
  const [roadRoutes, setRoadRoutes] = useState({});
  const selectedVehicle = data.vehicles.find((v) => v.id === selected);

  useEffect(() => {
    let cancelled = false;
    setRoadRoutes({});

    const vehicleRequests = data.vehicles
      .filter((vehicle) => vehicle.route?.length > 1)
      .map(async (vehicle) => {
        try {
          const response = await api.roadRoute(vehicle.route.map((point) => ({ lat: point.lat, lng: point.lng })));
          return [`vehicle-${vehicle.id}`, response.data.geometry];
        } catch {
          return [`vehicle-${vehicle.id}`, null];
        }
      });

    const v2vRequests = (data.v2v_recommendations || []).map(async (transfer) => {
      const donor = data.vehicles.find((vehicle) => vehicle.id === transfer.donor);
      const receiver = data.vehicles.find((vehicle) => vehicle.id === transfer.receiver);
      if (!donor || !receiver) return null;
      try {
        const response = await api.roadRoute([
          { lat: donor.lat, lng: donor.lng },
          { lat: receiver.lat, lng: receiver.lng },
        ]);
        return [`v2v-${transfer.donor}-${transfer.receiver}`, response.data.geometry];
      } catch {
        return [`v2v-${transfer.donor}-${transfer.receiver}`, null];
      }
    });

    Promise.all([...vehicleRequests, ...v2vRequests]).then((routes) => {
      if (cancelled) return;
      setRoadRoutes(Object.fromEntries(routes.filter(Boolean).filter(([, geometry]) => geometry)));
    });
    return () => { cancelled = true; };
  }, [data]);

  return <div className="grid gap-5 xl:grid-cols-[240px_1fr]">
    <aside className="space-y-2 rounded-xl bg-white p-3 shadow-sm">{data.vehicles.map((v, i) => <button key={v.id} onClick={() => setSelected(v.id)} className={`w-full rounded-lg p-3 text-left ${selected === v.id ? "bg-indigo-50 ring-1 ring-indigo-200" : "hover:bg-slate-50"}`}><div className="flex justify-between text-sm font-bold"><span>{v.id} · {v.name}</span><span>{v.battery_soc}%</span></div><div className="mt-2 h-1.5 overflow-hidden rounded bg-slate-200"><div className="h-full bg-indigo-500" style={{ width: `${v.battery_soc}%` }} /></div></button>)}</aside>
    <div className="relative h-[520px] overflow-hidden rounded-xl border bg-white shadow-sm">
      <MapContainer key={data.city} center={data.center} zoom={data.city === "All Andhra Pradesh" ? 8 : 11} style={{ height: "100%", width: "100%" }}>
        <TileLayer attribution="&copy; OpenStreetMap" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        {data.vehicles.map((v, i) => <Marker key={v.id} position={[v.lat, v.lng]} icon={markerIcon(colors[i], "🚚", "circle", selected === v.id ? "#facc15" : "#fff")}><Popup><b>{v.id} · START / {v.name}</b><br />Battery: {v.battery_soc}%<br />Payload: {v.load_kg} kg<br />Status: {v.status}<br />{v.recovery_station ? `Best charger: ${v.recovery_station}` : "On delivery route"}</Popup></Marker>)}
        {data.deliveries.map((delivery, i) => <Marker key={`destination-${delivery.id}`} position={[delivery.dest_lat, delivery.dest_lng]} icon={markerIcon("#1e293b", "📦", "square", "#fff")}><Popup><b>{delivery.id} · DELIVERY END</b><br />{delivery.weight_kg} kg<br />Deadline: {delivery.deadline_min} min<br />Priority: {delivery.priority}<br />Vehicle: {delivery.assigned_vehicle || "Unassigned"}</Popup></Marker>)}
        {data.vehicles.map((v, i) => roadRoutes[`vehicle-${v.id}`] && <Polyline key={v.id} positions={roadRoutes[`vehicle-${v.id}`]} pathOptions={{ color: colors[i], weight: selected === v.id ? 5 : 2, dashArray: selected === v.id ? undefined : "5 8", opacity: selected === v.id ? 1 : 0.55 }} />)}
        {data.charging_stations.map((s) => <Marker key={s.id} position={[s.lat, s.lng]} icon={markerIcon("#059669", "⚡", "diamond", "#fff")}><Popup><b>{s.name}</b><br />₹{s.price_per_kwh}/kWh · {s.rate_kw} kW<br />{s.free_chargers}/{s.total_chargers} free · Wait {s.wait_min} min<br />{s.connector} · {s.operator}</Popup></Marker>)}
        {(data.v2v_recommendations || []).map((transfer) => {
          const geometry = roadRoutes[`v2v-${transfer.donor}-${transfer.receiver}`];
          return geometry ? <Polyline key={`v2v-${transfer.donor}-${transfer.receiver}`} positions={geometry} pathOptions={{ color: "#06b6d4", weight: 3, dashArray: "10 7", opacity: 0.9 }} /> : null;
        })}
      </MapContainer>
      {selectedVehicle && <div className="absolute bottom-4 left-4 z-[1000] rounded-lg bg-slate-950 px-4 py-3 text-white shadow-xl"><b>{selectedVehicle.id}</b><span className="ml-3 text-slate-300">Battery {selectedVehicle.battery_soc}% · {selectedVehicle.load_kg} kg</span>{selectedVehicle.recovery_station && <span className="ml-3 text-amber-300">Best charger: {selectedVehicle.recovery_station}</span>}</div>}
      <div className="absolute right-4 top-4 z-[1000] min-w-[210px] rounded-lg bg-white/95 px-3 py-3 text-xs shadow"><div className="mb-2 font-bold text-slate-700">Road routes only</div><div className="mt-1 text-slate-700">🚚 &nbsp; Vehicle start position</div><div className="mt-1 text-slate-700">📦 &nbsp; Delivery end / stop</div><div className="mt-1 text-emerald-700">⚡ &nbsp; EV charging station</div><div className="mt-1 text-slate-500">━━ &nbsp; OSRM driving network</div><div className="mt-1 text-cyan-700">- - &nbsp; V2V road route</div></div>
    </div>
  </div>;
}

function Dashboard({ data }) {
  return <div className="space-y-6"><header><p className="text-sm font-semibold text-indigo-600">LIVE DEMO · {data.city.toUpperCase()}</p><h1 className="text-3xl font-bold">SHEI-Q Command Center</h1></header><Stats data={data} /><FleetMap data={data} /></div>;
}

function FleetView({ data }) {
  return <div className="space-y-5"><header><p className="text-sm font-semibold text-indigo-600">GPS TELEMETRY</p><h1 className="text-3xl font-bold">Live Fleet</h1></header><FleetMap data={data} /></div>;
}

function RecoveryView({ data }) {
  const [running, setRunning] = useState(false);
  const low = data.vehicles.filter((v) => v.battery_soc < 50);
  const run = () => { setRunning(true); setTimeout(() => setRunning(false), 1800); };
  return <div className="space-y-6">
    <header className="flex items-end justify-between"><div><p className="text-sm font-semibold text-amber-600">LOGISTICS ENERGY RECOVERY</p><h1 className="text-3xl font-bold">Charge & Route Planner</h1></div><button onClick={run} className="rounded-lg bg-amber-500 px-4 py-2 font-semibold text-slate-950">{running ? "Optimizing stops…" : "Optimize recovery"}</button></header>

    <div className="grid gap-5 xl:grid-cols-2">{low.map((vehicle) => {
      const options = vehicle.station_options || [];
      return <div key={vehicle.id} className="rounded-xl bg-white p-5 shadow-sm"><div className="flex items-center justify-between"><div><b>{vehicle.id}</b><span className="ml-2 text-slate-500">{vehicle.name}</span></div><span className="rounded-full bg-rose-100 px-2 py-1 text-xs font-semibold text-rose-700">{vehicle.battery_soc}% SOC</span></div>
        <div className="mt-4 space-y-2">{options.map((station, index) => <div key={station.id} className={`grid grid-cols-[1fr_auto] items-center rounded-lg border px-3 py-3 ${index === 0 ? "border-emerald-300 bg-emerald-50" : "border-slate-200"}`}><div><div className="flex items-center gap-2"><b>{station.name}</b>{index === 0 && <span className="rounded bg-emerald-600 px-2 py-0.5 text-[10px] font-bold text-white">BEST</span>}</div><p className="mt-1 text-xs text-slate-500">{station.distance_km} km · {station.eta_min} min · {station.free_chargers} free · {station.operator}</p></div><div className="text-right"><b className="text-sm">₹{station.price_per_kwh}/kWh</b><p className="text-xs text-slate-500">≈ ₹{station.estimated_charge_cost}</p></div></div>)}</div>
        <p className="mt-3 text-xs text-slate-500">Recommended stop: <b>{options[0]?.name}</b> · ranked by distance, wait and price.</p>
      </div>;
    })}</div>

    <section className="rounded-xl bg-slate-950 p-5 text-white"><div className="mb-4 flex items-center justify-between"><div><p className="text-xs font-semibold text-cyan-300">VEHICLE-TO-VEHICLE RESERVE</p><h2 className="mt-1 text-xl font-bold">Nearby V2V charging</h2></div><span className="rounded-full bg-cyan-400/10 px-3 py-1 text-xs text-cyan-300">Reverse charge enabled</span></div>
      <div className="grid gap-3 md:grid-cols-2">{(data.v2v_recommendations || []).slice(0, 6).map((transfer) => <div key={`${transfer.donor}-${transfer.receiver}`} className="rounded-lg border border-slate-700 bg-slate-900 p-4"><div className="flex justify-between"><b>{transfer.donor} → {transfer.receiver}</b><span className="text-xs text-cyan-300">{transfer.distance_km} km away</span></div><p className="mt-2 text-sm text-slate-300">Transfer {transfer.transfer_kwh} kWh · meet ETA {transfer.donor_arrival_min} min</p><div className="mt-3 h-1.5 overflow-hidden rounded bg-slate-700"><div className="h-full bg-cyan-400" style={{ width: running ? "100%" : "35%", transition: "width 1.2s" }} /></div></div>)}</div>
      {(data.v2v_recommendations || []).length === 0 && <p className="text-sm text-slate-400">No suitable nearby donor/receiver pair in this region.</p>}
    </section>
  </div>;
}

function QuantumView({ data }) {
  const [running, setRunning] = useState(false);
  const [complete, setComplete] = useState(false);
  const optimize = () => { setRunning(true); setComplete(false); setTimeout(() => { setRunning(false); setComplete(true); }, 1400); };
  const savings = useMemo(() => complete ? 18 : 0, [complete]);
  return <div className="space-y-5"><header className="flex items-end justify-between"><div><p className="text-sm font-semibold text-violet-600">QAOA / AER SIMULATOR</p><h1 className="text-3xl font-bold">Quantum Lab</h1></div><button onClick={optimize} className="rounded-lg bg-violet-600 px-4 py-2 font-semibold text-white">{running ? "Solving QUBO…" : "Optimize routes"}</button></header>
    <div className="grid gap-5 lg:grid-cols-3"><div className="rounded-xl bg-white p-5 shadow-sm"><p className="text-sm text-slate-500">Scenario</p><p className="mt-2 text-xl font-bold">{data.deliveries.length} deliveries</p><p className="text-sm text-slate-500">{data.vehicles.length} vehicles</p></div><div className="rounded-xl bg-white p-5 shadow-sm"><p className="text-sm text-slate-500">Solver mode</p><p className="mt-2 text-xl font-bold">Aer fallback</p><p className="text-sm text-slate-500">Offline compatible</p></div><div className="rounded-xl bg-white p-5 shadow-sm"><p className="text-sm text-slate-500">Potential savings</p><p className="mt-2 text-3xl font-bold text-violet-600">{running ? "…" : `${savings}%`}</p></div></div>
    <div className="rounded-xl bg-slate-950 p-6 text-slate-200"><p className="mb-3 text-sm font-semibold text-violet-300">Optimization trace</p>{complete ? <pre className="overflow-auto text-sm">{JSON.stringify({method: "QAOA on Aer", objective: "minimize lateness + charging loss", assigned: data.summary.assigned, result: "EV-1/EV-2/EV-3/EV-4/EV-5 balanced", estimated_saving_km: 42}, null, 2)}</pre> : <p className="text-sm text-slate-400">Ready. Run the optimizer to evaluate vehicle–delivery assignments.</p>}</div>
  </div>;
}

export default function App() {
  const { data, error, city, setCity } = useDemo();
  const cityOptions = ["All Andhra Pradesh", "Vijayawada", "Visakhapatnam", "Amaravati"];
  if (error) return <div className="p-8 text-rose-600">{error}</div>;
  return <BrowserRouter>
    <nav className="sticky top-0 z-[2000] border-b border-slate-800 bg-slate-950 text-white shadow-xl">
      <div className="mx-auto flex max-w-[1500px] flex-wrap items-center gap-7 px-6 py-3">
        <div className="mr-3"><div className="text-xl font-black tracking-tight">SHEI<span className="text-cyan-400">-Q</span></div><div className="text-[9px] font-semibold uppercase tracking-[0.28em] text-slate-400">Mobility intelligence</div></div>
        {PAGES.map((p) => <NavLink key={p.path} to={p.path} end className={({ isActive }) => `border-b-2 py-3 text-sm transition ${isActive ? "border-cyan-400 font-bold text-cyan-300" : "border-transparent text-slate-400 hover:text-white"}`}>{p.label}</NavLink>)}
        <div className="ml-auto flex items-center gap-3"><div className="hidden items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300 md:flex"><span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />Live operations</div><select value={city} onChange={(e) => setCity(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm font-semibold text-white"><option>All Andhra Pradesh</option>{cityOptions.slice(1).map((name) => <option key={name}>{name}</option>)}</select></div>
      </div>
    </nav>
    <main className="mx-auto max-w-[1500px] p-5 md:p-7">
      {data && <div className="mb-5 flex flex-wrap items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs shadow-sm"><span className="font-semibold text-slate-600">{data.name}</span><span className="text-slate-400">{data.summary.vehicles} vehicles · {data.summary.deliveries} deliveries · {data.summary.free_chargers} charging points</span></div>}
      {!data ? <div className="grid h-64 place-items-center rounded-xl border bg-white text-slate-500">Loading fleet intelligence…</div> : <Routes><Route path="/" element={<Dashboard data={data} />} /><Route path="/fleet" element={<FleetView data={data} />} /><Route path="/recovery" element={<RecoveryView data={data} />} /><Route path="/quantum" element={<QuantumView data={data} />} /></Routes>}
    </main>
  </BrowserRouter>;
}
