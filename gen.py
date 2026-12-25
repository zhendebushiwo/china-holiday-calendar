# -*- coding: utf-8 -*-
"""生成 2026-2028 中国节日 / 纪念日 / 二十四节气 订阅日历 (.ics)"""
import datetime as dt
from lunar_python import Lunar, Solar

YEARS = [2026, 2027, 2028]
START = dt.date(2026, 1, 1)
END = dt.date(2028, 12, 31)

# ---------- 固定公历节日 (月, 日, 名称, 分类) ----------
SOLAR_FIXED = [
    (1, 1, "元旦", "法定节假日"),
    (3, 8, "国际妇女节", "现代节日"),
    (3, 12, "植树节", "现代节日"),
    (5, 1, "国际劳动节", "法定节假日"),
    (5, 4, "五四青年节", "现代节日"),
    (6, 1, "国际儿童节", "现代节日"),
    (9, 10, "教师节", "现代节日"),
    (10, 1, "国庆节", "法定节假日"),
    # 纪念日
    (3, 5, "学雷锋纪念日", "纪念日"),
    (7, 1, "建党节", "纪念日"),
    (8, 1, "建军节", "纪念日"),
    (9, 3, "中国人民抗日战争胜利纪念日", "纪念日"),
    (9, 18, "九一八事变纪念日", "纪念日"),
    (9, 30, "烈士纪念日", "纪念日"),
    (10, 25, "抗美援朝纪念日", "纪念日"),
    (12, 13, "南京大屠杀死难者国家公祭日", "纪念日"),
    # 西方节日
    (2, 14, "情人节", "西方节日"),
    (10, 31, "万圣节", "西方节日"),
    (12, 24, "平安夜", "西方节日"),
    (12, 25, "圣诞节", "西方节日"),
]

# ---------- 农历节日 (农历月, 农历日, 名称, 分类) ----------
LUNAR_FESTIVALS = [
    (1, 1, "春节", "传统节日"),
    (1, 15, "元宵节", "传统节日"),
    (2, 2, "龙头节（龙抬头）", "传统节日"),
    (5, 5, "端午节", "传统节日"),
    (7, 7, "七夕节", "传统节日"),
    (7, 15, "中元节", "传统节日"),
    (8, 15, "中秋节", "传统节日"),
    (9, 9, "重阳节", "传统节日"),
    (12, 8, "腊八节", "传统节日"),
    (12, 23, "小年（北方）", "传统节日"),
]

# 二十四节气中文名
SOLAR_TERMS = [
    "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨",
    "立夏", "小满", "芒种", "夏至", "小暑", "大暑", "立秋", "处暑",
    "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪", "冬至",
]
# 清明同时属法定节假日
TERM_HOLIDAY = {"清明"}


def nth_weekday(year, month, weekday, nth):
    """返回某月第 nth 个周几(周一=0..周日=6)的日期"""
    d = dt.date(year, month, 1)
    offset = (weekday - d.weekday()) % 7
    return d + dt.timedelta(days=offset + 7 * (nth - 1))


def collect():
    events = []  # (date, summary, category)

    for y in YEARS:
        for m, d, name, cat in SOLAR_FIXED:
            events.append((dt.date(y, m, d), name, cat))

        # 母亲节: 5 月第二个周日; 父亲节: 6 月第三个周日
        events.append((nth_weekday(y, 5, 6, 2), "母亲节", "现代节日"))
        events.append((nth_weekday(y, 6, 6, 3), "父亲节", "现代节日"))
        # 感恩节: 11 月第四个周四
        events.append((nth_weekday(y, 11, 3, 4), "感恩节", "西方节日"))

        # 农历节日
        for lm, ld, name, cat in LUNAR_FESTIVALS:
            s = Lunar.fromYmd(y, lm, ld).getSolar()
            sd = dt.date(s.getYear(), s.getMonth(), s.getDay())
            if START <= sd <= END:
                events.append((sd, name, cat))

        # 除夕 = 春节前一天
        spring = Lunar.fromYmd(y, 1, 1).getSolar()
        spring_d = dt.date(spring.getYear(), spring.getMonth(), spring.getDay())
        chuxi = spring_d - dt.timedelta(days=1)
        if START <= chuxi <= END:
            events.append((chuxi, "除夕", "传统节日"))

        # 二十四节气
        table = Lunar.fromYmd(y, 1, 1).getJieQiTable()
        for name in SOLAR_TERMS:
            if name in table:
                t = table[name]
                sd = dt.date(t.getYear(), t.getMonth(), t.getDay())
                if sd.year == y:
                    cat = "法定节假日" if name in TERM_HOLIDAY else "二十四节气"
                    events.append((sd, name, cat))

    # 过滤范围并去重 (同日同名)
    seen = set()
    out = []
    for d, name, cat in events:
        if not (START <= d <= END):
            continue
        key = (d.isoformat(), name)
        if key in seen:
            continue
        seen.add(key)
        out.append((d, name, cat))
    out.sort(key=lambda x: (x[0], x[1]))
    return out


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    """按 75 字节折行（UTF-8 中文按字节计）"""
    res = []
    b = line.encode("utf-8")
    while len(b) > 75:
        cut = 75
        # 不要切断多字节字符
        while (b[cut] & 0xC0) == 0x80:
            cut -= 1
        res.append(b[:cut].decode("utf-8"))
        b = b" " + b[cut:]
    res.append(b.decode("utf-8"))
    return "\r\n".join(res)


def build_ics(events):
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Doubao//China Holidays//ZH",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:中国节日与纪念日",
        "X-WR-TIMEZONE:Asia/Shanghai",
        "X-WR-CALDESC:2026-2028 法定节假日、传统节日、纪念日、二十四节气",
    ]
    for i, (d, name, cat) in enumerate(events):
        nxt = (d + dt.timedelta(days=1)).strftime("%Y%m%d")
        ds = d.strftime("%Y%m%d")
        uid = f"holiday-{ds}-{i}@doubao.local"
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{now}",
            f"DTSTART;VALUE=DATE:{ds}",
            f"DTEND;VALUE=DATE:{nxt}",
            f"SUMMARY:{esc(name)}",
            f"CATEGORIES:{esc(cat)}",
            f"DESCRIPTION:{esc(cat)}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


if __name__ == "__main__":
    ev = collect()
    ics = build_ics(ev)
    with open("china-calendar.ics", "w", encoding="utf-8", newline="") as f:
        f.write(ics)
    print(f"事件数: {len(ev)}")
    from collections import Counter
    print(Counter(c for _, _, c in ev))
    for d, name, cat in ev:
        print(d.isoformat(), cat, name)
