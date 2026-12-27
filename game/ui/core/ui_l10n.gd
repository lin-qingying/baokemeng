extends RefCounted
## 多语言：从 res://data/ui/localization/strings.json 读取词条并注册到 TranslationServer。
## UI 代码统一用 tr("KEY") / Kit.label("KEY")，不把中文串散落在逻辑里。
## 第一阶段支持：简体中文（zh_CN）、英文（en）。

const STRINGS_PATH := "res://data/ui/localization/strings.json"
const DEFAULT_LOCALE := "zh_CN"
const SUPPORTED := ["zh_CN", "en"]

static var _loaded := false


static func ensure_loaded() -> void:
	if _loaded:
		return
	_loaded = true
	var text := FileAccess.get_file_as_string(STRINGS_PATH)
	if text == "":
		push_error("UIL10n: cannot read " + STRINGS_PATH)
		return
	var parsed = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("UIL10n: bad strings.json")
		return
	for locale in parsed.keys():
		var table: Dictionary = parsed[locale]
		var tr_res := Translation.new()
		tr_res.locale = str(locale)
		for k in table.keys():
			tr_res.add_message(str(k), str(table[k]))
		TranslationServer.add_translation(tr_res)


static func set_locale(locale: String) -> void:
	ensure_loaded()
	if locale in SUPPORTED:
		TranslationServer.set_locale(locale)


static func get_locale() -> String:
	var loc := TranslationServer.get_locale()
	if loc.begins_with("zh"):
		return "zh_CN"
	return "en" if loc.begins_with("en") else loc


static func next_locale(locale: String) -> String:
	if locale == "zh_CN":
		return "en"
	return "zh_CN"
