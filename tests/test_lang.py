from shortsforge.lang import count_units, list_langs, load_lang, reading_rate, spoken_text


def test_all_language_packs_load():
    codes = {l.code for l in list_langs()}
    assert {"vi", "ko", "en", "ja", "zh"} <= codes
    for lang in list_langs():
        assert lang.max_rate > 0 and lang.voices and lang.sample_text
        assert lang.font_file("title") and lang.font_file("subtitle")


def test_vietnamese_syllables():
    assert count_units("Tài xế này đang chạy vào con đường ven sông", "syllable") == 10
    assert count_units("Xe chạy 500m, rồi dừng!", "syllable") == 5


def test_korean_blocks():
    assert count_units("낚시하러 강변 길로 들어서던 운전자", "hangul_block") == 15
    assert count_units("GT-R 차량", "hangul_block") == 4  # GT, R + 2 khối


def test_english_words_and_cjk_chars():
    assert count_units("This driver was heading down a riverside road", "word") == 8
    assert count_units("釣りに行こうと", "char") == 7
    assert count_units("大家好，今天", "char") == 5


def test_asides_are_not_spoken():
    assert spoken_text("Thấy chốt là bỏ chạy (bắt tui đi nè~)") == "Thấy chốt là bỏ chạy"
    assert count_units("(ㅋㅋ)", "hangul_block") == 0


def test_reading_rate():
    lang = load_lang("vi")
    assert abs(reading_rate("một hai ba bốn", 2.0, lang.count_unit) - 2.0) < 1e-9
