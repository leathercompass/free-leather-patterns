#!/usr/bin/env python3
"""Rebuilds this repository from the public pages of www.leathercompass.com.

Only LeatherCompass's own patterns and articles are included. If a page has changed shape,
the script stops before it writes anything.
"""
import csv, io, json, re, shutil, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

SITE = "https://www.leathercompass.com"
ROOT = Path(__file__).resolve().parent.parent
LANGS = ["en", "es", "ru"]
UTM = "?utm_source=github&utm_medium=referral"
NAMES = {"en": "English", "es": "Español", "ru": "Русский"}

T = {
    "en": {
        "title": "Free leather patterns in PDF, with stitching holes marked",
        "intro": "The stitching holes on a leather pattern are drawn for one iron spacing. If yours is different, you have to mark them again. Patterns with a “Set your sizes” link can be redrawn for your stitching iron and your measurements; the others come in one size.",
        "by": "The patterns are designed by [LeatherCompass]({home}). They are free, with no sign-up.",
        "head": ("Pattern", "PDF", "Sizes"), "set": "Set your sizes", "one": "One size", "model": "3D model",
        "size_h": "How to change the size",
        "size": "Open the pattern maker for the project, pick your stitching iron and type your measurements. It redraws the pieces, spaces the holes again and works out the thread and leather. Download the result as a PDF for printing or an SVG for a drawing program.",
        "print_h": "How to print at full size",
        "print": ["Choose the PDF for your paper, A4 or Letter.", "Print at 100% scale (“Actual size”), not “Fit to page”.", "Measure the 30 mm or 1 inch square on the sheet with a ruler before you cut."],
        "articles": "Articles", "data_h": "Data",
        "data": ["every piece of the adjustable patterns at the default size, with dimensions, leather thickness and hole count", "the same pieces plus the range of every setting"],
        "right": "If a number here differs from the website, the website is right.",
        "lic_h": "License", "lic": "Text and data in this repository: [CC BY 4.0]({lic}). Credit LeatherCompass and link to {site}.",
        "upd": "Updated", "change": "Change the sizes", "page": "Pattern page with a 3D model", "orig": "Read on LeatherCompass",
    },
    "es": {
        "title": "Patrones de cuero gratis en PDF, con los agujeros de costura marcados",
        "intro": "Los agujeros de un patrón de cuero se dibujan para un solo paso de cincel. Si el tuyo es otro, hay que volver a marcarlos. Los patrones con el enlace «Pon tus medidas» se redibujan para tu cincel y tus medidas; los demás tienen un solo tamaño.",
        "by": "Los patrones son de [LeatherCompass]({home}). Son gratis y no piden registro.",
        "head": ("Patrón", "PDF", "Medidas"), "set": "Pon tus medidas", "one": "Un solo tamaño", "model": "modelo 3D",
        "size_h": "Cómo cambiar las medidas",
        "size": "Abre el generador del artículo, elige tu cincel y escribe tus medidas. El generador redibuja las piezas, reparte de nuevo los agujeros y calcula el hilo y el cuero. Descarga el resultado en PDF para imprimir o en SVG para un programa de dibujo.",
        "print_h": "Cómo imprimir a tamaño real",
        "print": ["Elige el PDF de tu papel, A4 o Letter (carta).", "Imprime al 100% («Tamaño real»), no con «Ajustar a la página».", "Antes de cortar, mide con una regla el cuadrado de 30 mm o de 1 pulgada de la hoja."],
        "articles": "Artículos", "data_h": "Datos",
        "data": ["todas las piezas de los patrones ajustables con las medidas por defecto: tamaño, grosor del cuero y número de agujeros (en inglés)", "las mismas piezas y el rango de cada ajuste (en inglés)"],
        "right": "Si un número de aquí no coincide con el de la web, vale el de la web.",
        "lic_h": "Licencia", "lic": "Textos y datos de este repositorio: [CC BY 4.0]({lic}). Menciona a LeatherCompass y enlaza a {site}.",
        "upd": "Actualizado", "change": "Cambiar las medidas", "page": "Página del patrón con modelo 3D", "orig": "Leer en LeatherCompass",
    },
    "ru": {
        "title": "Бесплатные выкройки из кожи в PDF с разметкой проколов",
        "intro": "Проколы на выкройке из кожи начерчены под один шаг пробойника. Если у вас другой, их приходится размечать заново. Выкройки со ссылкой «Задать размеры» перечерчиваются под ваш пробойник и ваши размеры, у остальных размер один.",
        "by": "Выкройки спроектированы в [LeatherCompass]({home}). Они бесплатные, регистрация не нужна.",
        "head": ("Выкройка", "PDF", "Размеры"), "set": "Задать размеры", "one": "Один размер", "model": "3D-модель",
        "size_h": "Как поменять размер",
        "size": "Откройте конструктор изделия, выберите свой пробойник и введите размеры. Конструктор перечертит детали, заново расставит проколы и посчитает нить и кожу. Результат скачивается в PDF для печати или в SVG для графического редактора.",
        "print_h": "Как распечатать в натуральную величину",
        "print": ["Выберите PDF под свою бумагу: A4 или Letter.", "Печатайте в масштабе 100% («Реальный размер»), а не «По размеру страницы».", "До раскроя измерьте линейкой квадрат 30 мм или 1 дюйм на листе."],
        "articles": "Статьи", "data_h": "Данные",
        "data": ["все детали выкроек с настройкой размеров: габариты, толщина кожи, число проколов при размерах по умолчанию (на английском)", "те же детали и диапазон каждой настройки (на английском)"],
        "right": "Если число здесь расходится с сайтом, верно число на сайте.",
        "lic_h": "Лицензия", "lic": "Тексты и данные этого репозитория: [CC BY 4.0]({lic}). Укажите LeatherCompass и дайте ссылку на {site}.",
        "upd": "Обновлено", "change": "Изменить размеры", "page": "Страница выкройки с 3D-моделью", "orig": "Читать на LeatherCompass",
    },
}


def get(path):
    for attempt in range(3):
        try:
            req = urllib.request.Request(SITE + path, headers={"User-Agent": "free-leather-patterns-updater"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3)


def need(ok, what):
    if not ok:
        raise SystemExit(f"Page layout changed: {what}")


def split(md):
    """Title, text before the first H2, and [(heading, body)] for every H2."""
    parts = re.split(r"^## (.+)\n", md, flags=re.M)
    title, _, lead = parts[0].strip().partition("\n")
    need(title.startswith("# "), f"no title in {title[:60]!r}")
    return title[2:], lead.strip(), [(h, b.strip()) for h, b in zip(parts[1::2], parts[2::2])]


def rows(text):
    lines = [[c.strip() for c in l.strip("|").split("|")] for l in text.splitlines() if l.startswith("|")]
    return [dict(zip(lines[0], r)) for r in lines[2:]]


def slugs(md, pattern):
    return list(dict.fromkeys(re.findall(pattern, md)))


def base(lang):
    return "" if lang == "en" else f"{lang}/"


def switch(lang, path, langs=LANGS):
    """Language links; path is relative to the language folder, None for the README."""
    up = "../" * ((path or "").count("/") + (lang != "en")) if path else ""
    out = []
    for l in langs:
        target = (f"README{'' if l == 'en' else '.' + l}.md") if path is None else up + base(l) + path
        out.append(f"**{NAMES[l]}**" if l == lang else f"[{NAMES[l]}]({target})")
    return " · ".join(out)


def maker(lang, slug, md, files):
    t, url = T[lang], f"{SITE}/{lang}/design/{slug}/"
    title, _, secs = split(md)
    title = re.sub(r" (in any size|a medida|под свой размер)$", "", title.split(" — ")[0])
    need(len(secs) >= 4 and "### " in secs[0][1], f"{lang}/{slug} sections")
    result = re.split(r"^### .+\n", secs[0][1], flags=re.M)[1].strip()
    summary, _, table = result.partition("\n\n")
    pieces, params = rows(table), rows(secs[1][1])
    need(pieces and params, f"{lang}/{slug} tables")
    pdf = {p: f"{SITE}/{lang}/design/{slug}-{p.lower()}.pdf" for p in ("A4", "Letter")}
    need(all(u in md for u in pdf.values()), f"{lang}/{slug} PDF links")
    path = f"patterns/{slug}.md"
    files[base(lang) + path] = f"""# {title}

{switch(lang, path)}

[{t['change']}]({url}{UTM}) · PDF: [A4]({pdf['A4']}) · [Letter]({pdf['Letter']})

![{title}]({SITE}/{lang}/design/{slug}.png)

{summary}

{table}

![{title}: PDF]({SITE}/{lang}/design/{slug}-pattern.png)

## {secs[1][0]}

{secs[1][1]}

## {secs[2][0]}

{secs[2][1]}
"""
    return {"id": slug, "name": title, "adjustable": True, "url": url, "pdf": pdf, "default_result": summary, "pieces": pieces, "parameters": params}


def own(lang, slug, md, files):
    t, url = T[lang], f"{SITE}/{lang}/p/leathercompass/{slug}/"
    title, lead, secs = split(md)
    title = re.sub(r"( by|,| de) LeatherCompass$", "", title)
    intro, _, facts = lead.partition("\n\n")
    links = re.findall(rf"{SITE}/files/leathercompass/[^\s,)]+\.pdf", md)
    pdf = {p: next((u for u in links if u.endswith(f"-{p}.pdf")), None) for p in ("A4", "Letter")}
    need(all(pdf.values()) and len(secs) >= 3, f"{lang}/{slug} PDF links or sections")
    image = re.search(r"!\[[^]]*\]\(([^)?]+)", md)
    need(image, f"{lang}/{slug} image")
    facts = [l for l in facts.splitlines() if l.startswith("- **") and "https://" not in l]
    path = f"patterns/{slug}.md"
    body = "\n\n".join(f"## {h}\n\n{b}" for h, b in secs[:3])
    files[base(lang) + path] = f"""# {title}

{switch(lang, path)}

[{t['page']}]({url}{UTM}) · PDF: [A4]({pdf['A4']}) · [Letter]({pdf['Letter']})

![{title}]({image[1]})

{intro}

{chr(10).join(facts)}

{body}
"""
    fact = dict(re.match(r"- \*\*(.+?):\*\* (.+)", l).groups() for l in facts)
    return {"id": slug, "name": title, "adjustable": False, "url": url, "pdf": pdf, "facts": fact}


def article(lang, slug, md, langs, files):
    title, lead, secs = split(md)
    # sections that recommend other makers' patterns stay on the website
    secs = [(h, b) for h, b in secs if not re.search(rf"{SITE}/{lang}/p/(?!leathercompass/)", b)]
    path = f"articles/{slug}.md"
    body = "\n\n".join(f"## {h}\n\n{b}" for h, b in secs)
    files[base(lang) + path] = f"""# {title}

{switch(lang, path, langs)}

[{T[lang]['orig']}]({SITE}/{lang}/guide/{slug}/{UTM})

{lead}

{body}
"""
    return title, path


def readme(lang, items, articles, today):
    t = T[lang]
    b = base(lang)
    table = "\n".join(
        f"| [{i['name']}]({b}patterns/{i['id']}.md) | [A4]({i['pdf']['A4']}) · [Letter]({i['pdf']['Letter']}) | "
        + (f"[{t['set']}]({i['url']}{UTM})" if i["adjustable"] else f"{t['one']} · [{t['model']}]({i['url']}{UTM})") + " |"
        for i in items)
    arts = f"## {t['articles']}\n\n" + "\n".join(f"- [{n}]({b}{p})" for n, p in articles) + "\n\n" if articles else ""
    steps = "\n".join(f"{n}. {s}" for n, s in enumerate(t["print"], 1))
    return f"""# {t['title']}

{switch(lang, None)}

{t['intro']}

{t['by'].format(home=f'{SITE}/{lang}/{UTM}')}

| {' | '.join(t['head'])} |
| --- | --- | --- |
{table}

## {t['size_h']}

{t['size']}

## {t['print_h']}

{steps}

{arts}## {t['data_h']}

- [data/pieces.csv](data/pieces.csv): {t['data'][0]}
- [data/patterns.json](data/patterns.json): {t['data'][1]}

{t['right']}

## {t['lic_h']}

{t['lic'].format(lic='LICENSE', site=SITE)}

{t['upd']}: {today}
"""


def build():
    """Every generated file as {path: text}, with @DATE@ where the update date goes."""
    with ThreadPoolExecutor(8) as pool:
        index = dict(zip(["design", "own", *LANGS], pool.map(get, ["/en/design.md", "/en/a/leathercompass.md", *(f"/{l}/guide.md" for l in LANGS)])))
        makers = slugs(index["design"], rf"^## \[.+?\]\({SITE}/en/design/([a-z0-9-]+)/\)".replace("^", "(?m:^)"))
        owns = slugs(index["own"], rf"{SITE}/en/p/leathercompass/([a-z0-9-]+)/")
        guides = {l: slugs(index[l], rf"{SITE}/{l}/guide/([a-z0-9-]+)/") for l in LANGS}
        need(makers and owns and guides["en"], "lists of patterns and articles")
        paths = [f"/{l}/design/{s}.md" for l in LANGS for s in makers]
        paths += [f"/{l}/p/leathercompass/{s}.md" for l in LANGS for s in owns]
        paths += [f"/{l}/guide/{s}.md" for l in LANGS for s in guides[l]]
        page = dict(zip(paths, pool.map(get, paths)))

    files, english = {}, []
    for l in LANGS:
        items = [maker(l, s, page[f"/{l}/design/{s}.md"], files) for s in makers]
        items += [own(l, s, page[f"/{l}/p/leathercompass/{s}.md"], files) for s in owns]
        arts = [article(l, s, page[f"/{l}/guide/{s}.md"], [x for x in LANGS if s in guides[x]], files) for s in guides[l]]
        files["README.md" if l == "en" else f"README.{l}.md"] = readme(l, items, arts, "@DATE@")
        english = english or items
    files["data/patterns.json"] = json.dumps({"source": SITE, "license": "CC-BY-4.0", "updated": "@DATE@", "patterns": english}, ensure_ascii=False, indent=2) + "\n"
    pieces = [{"pattern": i["id"], **p} for i in english for p in i.get("pieces", [])]
    files["data/pieces.csv"] = pieces
    return files


def main():
    files = build()
    data = ROOT / "data/patterns.json"
    old = json.loads(data.read_text())["updated"] if data.exists() else None

    def text(value, day):
        if isinstance(value, str):
            return value.replace("@DATE@", day)
        out = io.StringIO()
        w = csv.DictWriter(out, list(value[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(value)
        return out.getvalue()

    folders = ["patterns", "articles", *(f"{l}/{d}" for l in LANGS if l != "en" for d in ("patterns", "articles"))]
    present = {str(p.relative_to(ROOT)) for f in folders for p in (ROOT / f).glob("*.md")}
    same = old and present <= set(files) and all((ROOT / p).exists() and (ROOT / p).read_text() == text(v, old) for p, v in files.items())
    if same:
        print("No changes on the website.")
        return
    for f in folders:
        shutil.rmtree(ROOT / f, ignore_errors=True)
    for p, v in files.items():
        (ROOT / p).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / p).write_text(text(v, date.today().isoformat()))
    print(f"Updated: {len(files)} files.")


if __name__ == "__main__":
    main()
