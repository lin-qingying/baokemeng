extends "res://scripts/pp_engine.gd"
## 宝可梦星球 · PPWorld 正式地图入口
## 默认加载真新镇样板世界（192×192m 生活化小镇）；可用 --region=<id> 或 --data=... 切换其他数据集。
## 引擎回归数据（res://data/ppworld/）仍由 pp_baseline.tscn 入口加载。

const DEFAULT_REGION_ROOT := "res://data/ppworld_regions/pallet_town_sample/"
const REGIONS_ROOT := "res://data/ppworld_regions/"


func _data_root() -> String:
	if _args.has("region"):
		return REGIONS_ROOT + str(_args["region"]) + "/"
	if _args.has("data"):
		var d := str(_args["data"])
		if not d.contains("://"):
			return REGIONS_ROOT + d + "/"
		return d
	if _args.has("chunk-size"):
		var cs := int(_args["chunk-size"])
		if cs != 64:
			return "res://data/ppworld_variants/chunk_%d/" % cs
	return DEFAULT_REGION_ROOT
