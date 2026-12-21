"""Offline regional demo data and route planning."""
from fastapi import APIRouter, Query

router = APIRouter()

CITIES = {
    "Vijayawada": {
        "name": "Vijayawada Smart Fleet", "center": [16.5062, 80.6480],
        "vehicles": [
            {"id":"VJ-1","name":"Krishna Volt","lat":16.5062,"lng":80.6480,"battery_soc":88,"battery_soh":98,"capacity_kwh":50,"load_kg":0,"status":"idle"},
            {"id":"VJ-2","name":"Benz Circle EV","lat":16.5069,"lng":80.6483,"battery_soc":61,"battery_soh":95,"capacity_kwh":40,"load_kg":0,"status":"delivering"},
            {"id":"VJ-3","name":"MG Road EV","lat":16.5177,"lng":80.6207,"battery_soc":43,"battery_soh":92,"capacity_kwh":30,"load_kg":0,"status":"idle"},
            {"id":"VJ-4","name":"Kanaka EV","lat":16.4873,"lng":80.6939,"battery_soc":29,"battery_soh":89,"capacity_kwh":30,"load_kg":0,"status":"idle"},
            {"id":"VJ-5","name":"Railway Hub EV","lat":16.5167,"lng":80.6188,"battery_soc":74,"battery_soh":97,"capacity_kwh":50,"load_kg":0,"status":"delivering"},
            {"id":"VJ-6","name":"NTR Circle Volt","lat":16.5042,"lng":80.6351,"battery_soc":52,"battery_soh":93,"capacity_kwh":40,"load_kg":0,"status":"idle"},
            {"id":"VJ-7","name":"Poranki EV","lat":16.4759,"lng":80.6858,"battery_soc":36,"battery_soh":91,"capacity_kwh":30,"load_kg":0,"status":"idle"},
            {"id":"VJ-8","name":"Gollapudi Volt","lat":16.5683,"lng":80.6644,"battery_soc":83,"battery_soh":98,"capacity_kwh":60,"load_kg":0,"status":"idle"},
        ],
        "deliveries": [
            {"id":"VD-1","dest_lat":16.5402,"dest_lng":80.5059,"weight_kg":140,"deadline_min":55,"priority":1,"assigned_vehicle":None,"status":"pending"},
            {"id":"VD-2","dest_lat":16.4361,"dest_lng":80.6944,"weight_kg":95,"deadline_min":75,"priority":2,"assigned_vehicle":None,"status":"pending"},
            {"id":"VD-3","dest_lat":16.5726,"dest_lng":80.3571,"weight_kg":180,"deadline_min":100,"priority":3,"assigned_vehicle":None,"status":"pending"},
            {"id":"VD-4","dest_lat":16.5186,"dest_lng":80.6177,"weight_kg":105,"deadline_min":65,"priority":1,"assigned_vehicle":None,"status":"pending"},
            {"id":"VD-5","dest_lat":16.4931,"dest_lng":80.7041,"weight_kg":220,"deadline_min":90,"priority":2,"assigned_vehicle":None,"status":"pending"},
            {"id":"VD-6","dest_lat":16.4329,"dest_lng":80.5432,"weight_kg":75,"deadline_min":125,"priority":3,"assigned_vehicle":None,"status":"pending"},
        ],
        "stations": [
            {"id":"VCS-1","name":"Benz Circle Fast Charge","lat":16.5069,"lng":80.6483,"total_chargers":8,"free_chargers":4,"rate_kw":60,"wait_min":5,"price_per_kwh":18.5,"connector":"CCS2 + CHAdeMO","operator":"GreenGrid"},
            {"id":"VCS-2","name":"Gannavaram Hub","lat":16.5522,"lng":80.8016,"total_chargers":6,"free_chargers":2,"rate_kw":50,"wait_min":12,"price_per_kwh":15.8,"connector":"CCS2","operator":"VoltWay"},
        ],
    },
    "Visakhapatnam": {
        "name": "Vizag Coastal Fleet", "center": [17.6868, 83.2185],
        "vehicles": [
            {"id":"VZ-1","name":"RK Beach Volt","lat":17.7125,"lng":83.3147,"battery_soc":79,"battery_soh":97,"capacity_kwh":50,"load_kg":0,"status":"idle"},
            {"id":"VZ-2","name":"Dwaraka EV","lat":17.7268,"lng":83.3008,"battery_soc":56,"battery_soh":94,"capacity_kwh":40,"load_kg":0,"status":"delivering"},
            {"id":"VZ-3","name":"Gajuwaka Volt","lat":17.6859,"lng":83.2018,"battery_soc":38,"battery_soh":91,"capacity_kwh":30,"load_kg":0,"status":"idle"},
            {"id":"VZ-4","name":"Madhurawada EV","lat":17.8030,"lng":83.3523,"battery_soc":24,"battery_soh":87,"capacity_kwh":30,"load_kg":0,"status":"idle"},
            {"id":"VZ-5","name":"Airport Road Volt","lat":17.7212,"lng":83.2242,"battery_soc":71,"battery_soh":96,"capacity_kwh":50,"load_kg":0,"status":"delivering"},
            {"id":"VZ-6","name":"Anakapalle EV","lat":17.6915,"lng":83.0031,"battery_soc":47,"battery_soh":92,"capacity_kwh":40,"load_kg":0,"status":"idle"},
            {"id":"VZ-7","name":"Rushikonda Volt","lat":17.7837,"lng":83.3848,"battery_soc":33,"battery_soh":89,"capacity_kwh":30,"load_kg":0,"status":"idle"},
            {"id":"VZ-8","name":"Steel Plant EV","lat":17.6859,"lng":83.2018,"battery_soc":86,"battery_soh":98,"capacity_kwh":60,"load_kg":0,"status":"idle"},
        ],
        "deliveries": [
            {"id":"VZD-1","dest_lat":17.7212,"dest_lng":83.3142,"weight_kg":160,"deadline_min":60,"priority":1,"assigned_vehicle":None,"status":"pending"},
            {"id":"VZD-2","dest_lat":17.6866,"dest_lng":83.0081,"weight_kg":110,"deadline_min":85,"priority":2,"assigned_vehicle":None,"status":"pending"},
            {"id":"VZD-3","dest_lat":17.7524,"dest_lng":83.3379,"weight_kg":75,"deadline_min":115,"priority":3,"assigned_vehicle":None,"status":"pending"},
            {"id":"VZD-4","dest_lat":17.7411,"dest_lng":83.2380,"weight_kg":145,"deadline_min":70,"priority":1,"assigned_vehicle":None,"status":"pending"},
            {"id":"VZD-5","dest_lat":17.6800,"dest_lng":83.0205,"weight_kg":190,"deadline_min":95,"priority":2,"assigned_vehicle":None,"status":"pending"},
            {"id":"VZD-6","dest_lat":17.8142,"dest_lng":83.3816,"weight_kg":60,"deadline_min":135,"priority":3,"assigned_vehicle":None,"status":"pending"},
        ],
        "stations": [
            {"id":"VZC-1","name":"Beach Road Charge","lat":17.7109,"lng":83.3152,"total_chargers":10,"free_chargers":6,"rate_kw":60,"wait_min":3,"price_per_kwh":19.2,"connector":"CCS2","operator":"CoastalCharge"},
            {"id":"VZC-2","name":"Gajuwaka Depot","lat":17.6859,"lng":83.2017,"total_chargers":8,"free_chargers":3,"rate_kw":50,"wait_min":10,"price_per_kwh":16.4,"connector":"CCS2 + GB/T","operator":"VoltWay"},
        ],
    },
    "Amaravati": {
        "name": "Amaravati Capital Fleet", "center": [16.5418, 80.5150],
        "vehicles": [
            {"id":"AM-1","name":"Secretariat Volt","lat":16.5727,"lng":80.5182,"battery_soc":92,"battery_soh":99,"capacity_kwh":60,"load_kg":0,"status":"idle"},
            {"id":"AM-2","name":"Capital EV","lat":16.5079,"lng":80.5185,"battery_soc":68,"battery_soh":96,"capacity_kwh":50,"load_kg":0,"status":"delivering"},
            {"id":"AM-3","name":"Velagapudi Volt","lat":16.5233,"lng":80.5049,"battery_soc":46,"battery_soh":93,"capacity_kwh":40,"load_kg":0,"status":"idle"},
            {"id":"AM-4","name":"Mangalagiri EV","lat":16.4419,"lng":80.5728,"battery_soc":32,"battery_soh":90,"capacity_kwh":30,"load_kg":0,"status":"idle"},
            {"id":"AM-5","name":"Assembly Road EV","lat":16.5481,"lng":80.5102,"battery_soc":77,"battery_soh":97,"capacity_kwh":50,"load_kg":0,"status":"delivering"},
            {"id":"AM-6","name":"Riverfront Volt","lat":16.5271,"lng":80.4535,"battery_soc":58,"battery_soh":94,"capacity_kwh":40,"load_kg":0,"status":"idle"},
            {"id":"AM-7","name":"Thullur EV","lat":16.5285,"lng":80.4676,"battery_soc":41,"battery_soh":91,"capacity_kwh":30,"load_kg":0,"status":"idle"},
            {"id":"AM-8","name":"Ennadu Volt","lat":16.4622,"lng":80.6068,"battery_soc":89,"battery_soh":99,"capacity_kwh":60,"load_kg":0,"status":"idle"},
        ],
        "deliveries": [
            {"id":"AMD-1","dest_lat":16.5732,"dest_lng":80.5215,"weight_kg":130,"deadline_min":50,"priority":1,"assigned_vehicle":None,"status":"pending"},
            {"id":"AMD-2","dest_lat":16.4380,"dest_lng":80.5662,"weight_kg":90,"deadline_min":80,"priority":2,"assigned_vehicle":None,"status":"pending"},
            {"id":"AMD-3","dest_lat":16.4812,"dest_lng":80.6501,"weight_kg":200,"deadline_min":120,"priority":3,"assigned_vehicle":None,"status":"pending"},
            {"id":"AMD-4","dest_lat":16.5541,"dest_lng":80.5062,"weight_kg":115,"deadline_min":60,"priority":1,"assigned_vehicle":None,"status":"pending"},
            {"id":"AMD-5","dest_lat":16.5268,"dest_lng":80.4610,"weight_kg":155,"deadline_min":85,"priority":2,"assigned_vehicle":None,"status":"pending"},
            {"id":"AMD-6","dest_lat":16.4488,"dest_lng":80.5993,"weight_kg":85,"deadline_min":110,"priority":3,"assigned_vehicle":None,"status":"pending"},
        ],
        "stations": [
            {"id":"AMC-1","name":"Secretariat Hub","lat":16.5742,"lng":80.5178,"total_chargers":12,"free_chargers":7,"rate_kw":80,"wait_min":2,"price_per_kwh":17.6,"connector":"CCS2","operator":"CapitalEnergy"},
            {"id":"AMC-2","name":"Mangalagiri Charge","lat":16.4419,"lng":80.5728,"total_chargers":6,"free_chargers":3,"rate_kw":50,"wait_min":8,"price_per_kwh":14.9,"connector":"CCS2 + CHAdeMO","operator":"GreenGrid"},
        ],
    },
}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    from math import atan2, cos, radians, sin, sqrt
    dlat, dlng = radians(lat2-lat1), radians(lng2-lng1)
    a = sin(dlat/2)**2 + cos(radians(lat1))*cos(radians(lat2))*sin(dlng/2)**2
    return 6371 * 2 * atan2(sqrt(a), sqrt(1-a))


def build_city(city: str) -> dict:
    source = CITIES[city]
    vehicles = [dict(v) for v in source["vehicles"]]
    deliveries = [dict(d) for d in source["deliveries"]]
    stations = [dict(s) for s in source["stations"]]
    assigned = 0

    for delivery in sorted(deliveries, key=lambda d: (d["priority"], d["deadline_min"])):
        available = min(
            (v for v in vehicles if v["battery_soc"] >= 10 and v["load_kg"] + delivery["weight_kg"] <= 600),
            key=lambda v: ((v["lat"]-delivery["dest_lat"])**2 + (v["lng"]-delivery["dest_lng"])**2, v["load_kg"]),
            default=None,
        )
        if available:
            delivery["assigned_vehicle"] = available["id"]
            delivery["status"] = "assigned"
            available["load_kg"] += delivery["weight_kg"]
            assigned += 1

    for vehicle in vehicles:
        assigned_deliveries = [d for d in deliveries if d["assigned_vehicle"] == vehicle["id"]]
        nearest = min(stations, key=lambda s: (s["lat"]-vehicle["lat"])**2 + (s["lng"]-vehicle["lng"])**2)
        vehicle["route"] = [{"lat":vehicle["lat"],"lng":vehicle["lng"],"label":vehicle["id"]}] + [
            {"lat":d["dest_lat"],"lng":d["dest_lng"],"label":d["id"]} for d in assigned_deliveries
        ]
        station_options = []
        for station in stations:
            distance = haversine_km(vehicle["lat"], vehicle["lng"], station["lat"], station["lng"])
            energy_needed = max(0, 80 - vehicle["battery_soc"]) * vehicle["capacity_kwh"] / 100
            cost = energy_needed * station["price_per_kwh"]
            eta = max(8, round(distance / 30 * 60 + station["wait_min"]))
            station_options.append({**station, "distance_km":round(distance,1), "eta_min":eta,
                                    "estimated_charge_cost":round(cost,0),
                                    "rank_score":round(distance + cost/30 + station["wait_min"]/2,2)})
        station_options.sort(key=lambda s: s["rank_score"])
        vehicle["station_options"] = station_options

        if vehicle["battery_soc"] < 50:
            vehicle["recovery_station"] = station_options[0]["id"]
            best = station_options[0]
            vehicle["route"].append({"lat":best["lat"],"lng":best["lng"],"label":best["id"]})

    v2v = []
    for donor in vehicles:
        if donor["battery_soc"] >= 65:
            for receiver in vehicles:
                if receiver["battery_soc"] < 50:
                    distance = haversine_km(donor["lat"],donor["lng"],receiver["lat"],receiver["lng"])
                    if distance <= 18:
                        transfer_kwh = 5
                        v2v.append({"donor":donor["id"],"receiver":receiver["id"],"distance_km":round(distance,1),
                                    "transfer_kwh":transfer_kwh,
                                    "donor_arrival_min":round(distance/25*60),
                                    "status":"recommended"})
    v2v.sort(key=lambda x: x["distance_km"])

    return {
        "name": source["name"], "city": city, "center": source["center"],
        "vehicles": vehicles, "deliveries": deliveries, "charging_stations": stations, "v2v_recommendations": v2v,
        "summary": {"vehicles":len(vehicles),"deliveries":len(deliveries),"assigned":assigned,
                    "low_battery":sum(v["battery_soc"] < 50 for v in vehicles),
                    "free_chargers":sum(s["free_chargers"] for s in stations),"offline":True},
    }


@router.get("/demo")
def demo(city: str = Query("All Andhra Pradesh", description="City or All Andhra Pradesh")) -> dict:
    if city != "All Andhra Pradesh":
        if city not in CITIES:
            city = "Vijayawada"
        result = build_city(city)
        result["cities"] = list(CITIES)
        return result

    all_vehicles, all_deliveries, all_stations, all_v2v = [], [], [], []
    for name in CITIES:
        result = build_city(name)
        all_vehicles.extend(result["vehicles"])
        all_deliveries.extend(result["deliveries"])
        all_stations.extend(result["charging_stations"])
        all_v2v.extend(result["v2v_recommendations"])
    return {
        "name":"Andhra Pradesh Mobility Grid", "city":"All Andhra Pradesh",
        "center":[16.9,81.2], "cities":list(CITIES),
        "vehicles":all_vehicles, "deliveries":all_deliveries,
        "charging_stations":all_stations, "v2v_recommendations":all_v2v,
        "summary":{"vehicles":len(all_vehicles),"deliveries":len(all_deliveries),
                   "assigned":sum(d["status"]=="assigned" for d in all_deliveries),
                   "low_battery":sum(v["battery_soc"]<50 for v in all_vehicles),
                   "free_chargers":sum(s["free_chargers"] for s in all_stations),"offline":True},
    }
