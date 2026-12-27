extends RefCounted
## PPWorld 坐标转换模块
## 数据流：Geographic (lon,lat,elev) -> Global Map Coordinates (equirectangular meters / blueprint px)
##        -> Local Runtime Coordinates (Godot Vector3, 米)

const DEFAULT_PATH := "res://data/ppworld/coordinate_system.json"

var radius_km := 3200.0
var deg_m := 55850.51
var origin_lon := 86.0
var origin_lat := 31.0
var m_lon := 47872.0
var m_lat := 55850.51
var px_per_deg := 20.0
var loaded := false


func _init(path: String = DEFAULT_PATH) -> void:
	var txt := FileAccess.get_file_as_string(path)
	if txt == "":
		push_error("PPCoords: cannot read " + path)
		return
	var d = JSON.parse_string(txt)
	if typeof(d) != TYPE_DICTIONARY:
		push_error("PPCoords: bad json " + path)
		return
	radius_km = float(d["planet"]["radius_km"])
	deg_m = float(d["planet"]["deg_meters"])
	var lp: Dictionary = d["local_projection"]
	origin_lon = float(lp["origin"]["lon"])
	origin_lat = float(lp["origin"]["lat"])
	m_lon = float(lp["meters_per_degree_lon"])
	m_lat = float(lp["meters_per_degree_lat"])
	px_per_deg = float(d["global_projection"]["blueprint_px_per_degree"])
	loaded = true


func geo_to_local(lon: float, lat: float, elev: float = 0.0) -> Vector3:
	return Vector3((lon - origin_lon) * m_lon, elev, (origin_lat - lat) * m_lat)


func local_to_geo(p: Vector3) -> Vector2:
	return Vector2(origin_lon + p.x / m_lon, origin_lat - p.z / m_lat)


## 全球等距圆柱米制坐标：数值可达 1e7 米，使用 double 标量返回（Array），避免 Vector2 float32 精度损失
func geo_to_global_equirect_m(lon: float, lat: float) -> Array:
	return [(lon + 180.0) * deg_m, (90.0 - lat) * deg_m]


func geo_to_blueprint_px(lon: float, lat: float) -> Vector2:
	return Vector2((lon + 180.0) * px_per_deg, (90.0 - lat) * px_per_deg)


func blueprint_px_to_geo(px: Vector2) -> Vector2:
	return Vector2(px.x / px_per_deg - 180.0, 90.0 - px.y / px_per_deg)


func self_test() -> Dictionary:
	var lon0 := origin_lon + 0.002
	var lat0 := origin_lat - 0.001
	var p := geo_to_local(lon0, lat0, 12.5)
	var g := local_to_geo(p)
	var roundtrip_deg := maxf(absf(g.x - lon0), absf(g.y - lat0))
	var px := geo_to_blueprint_px(86.0, 31.0)
	var gm := geo_to_global_equirect_m(86.0, 31.0)
	var proj_err := maxf(absf(float(gm[0]) - px.x / px_per_deg * deg_m), absf(float(gm[1]) - px.y / px_per_deg * deg_m))
	var back := blueprint_px_to_geo(px)
	return {
		"loaded": loaded,
		"origin_roundtrip_err_deg": roundtrip_deg,
		"projection_consistency_err_m": proj_err,
		"blueprint_roundtrip_err_deg": maxf(absf(back.x - 86.0), absf(back.y - 31.0)),
		"sample_local": [p.x, p.y, p.z],
		"ok": loaded and roundtrip_deg < 1e-5 and proj_err < 0.01,
	}
