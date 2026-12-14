# Primerjava modelov: Qwen3 8B in Qwen3.8 27B

InboxSumm, 14. december 2026

## Povzetek

Oba modela sta prebrala istih 55 izmišljenih dobavnic, z isto kodo in istimi
preverjanji. Na preprostih dobavnicah med njima ni razlike. Na težjih je 27B
pravilno prebral 906 od 907 polj, 8B pa 877, vendar je 27B porabil približno
3,6-krat več časa. Nobeden ni povzročil napačno sprejete dobavnice, ker vsako
branje preveri koda.

## Modela

| | Qwen3 8B | Qwen3.8 27B |
|---|---|---|
| Oznaka v Ollami | `qwen3:8b-q4_K_M` | `qwen3.8:27b-mtp-q4_K_M` |
| ID | `500a1f067a9f` | `22130167c4c2` |
| Parametri | 8,2 milijarde | 27,3 milijarde |
| Kvantizacija | Q4_K_M | Q4_K_M |
| Velikost na disku | 5,2 GB | 17 GB |
| Kje teče (RTX 5070 Ti, 16 GB) | v celoti na grafični kartici | 76 % na kartici, 24 % na procesorju |

## Kako modela delata v programu

Oba dobita popolnoma enako nalogo, zamenja se samo model:

1. Program iz PDF-ja prebere besedilo. Model slike dokumenta ne vidi.
2. Model dobi navodila, besedilo in ime našega podjetja.
3. Vrniti mora JSON z vnaprej določenimi polji: številka, datum, dobavitelj, naslovi stolpcev, postavke in skupni znesek.
4. Koda preveri vsako vrednost. Model o sprejemu ne odloča.

Nastavitve: temperatura 0, seme 1, okno 8192, brez načina razmišljanja.

## Rezultati

| | 8B | 27B |
|---|---|---|
| Pravilna polja, 30 dobavnic znanih oblik | 523 / 523 | 523 / 523 |
| Pravilna polja, 25 težjih dobavnic | 877 / 907 (96,7 %) | **906 / 907 (99,9 %)** |
| Težje dobavnice v pregledu (potrebnih 10) | 13 | **10** |
| Napačno sprejete, vseh 55 | 0 | 0 |
| Čas za 55 dobavnic, z nalaganjem modela | **178 s** | 639 s |
| Povprečno na dobavnico | **približno 3 s** | približno 12 s |

Polja so primerjana po preverjanju. Zavrnjena vrednost je prazna, zato šteje kot
pravilna samo, če podatka na dobavnici res ni.

### Težje dobavnice po oblikah

| Oblika | 8B | 27B |
|---|---|---|
| `barve`: podatki o naročilu pred podatki o dobavi | 87 / 87 | 87 / 87 |
| `kmetija`: podatki v stavkih, tabela brez cen | 92 / 99 | 99 / 99 |
| `polica`: dobavitelj samo v nogi | 83 / 83 | 82 / 83 |
| `servis`: količina v prvem stolpcu | 83 / 83 | 83 / 83 |
| `zmaj`: dve strani, 24 do 30 postavk, brez cen | 532 / 555 | 555 / 555 |

## Kje se razlikujeta

**Manjkajoči podatki.** Na šestih težjih dobavnicah namenoma manjka številka,
datum ali dobavitelj. 27B je polje petkrat pustil prazno, 8B nikoli:

| Dobavnica | Manjka | 8B je vpisal | 27B je vpisal |
|---|---|---|---|
| h02 | številka | `dobavnica` | prazno |
| h06 | datum | datum naročila | prazno |
| h09 | dobavitelj | `Izdajatelj / Issuer:` | prazno |
| h11 | številka | številko naročila | prazno |
| h17 | datum | datum naročila | prazno |
| h23 | dobavitelj | ime kupca | naslov dobavitelja |

Vse napačne vrednosti je preverjanje ujelo.

**Tabele brez cen.** 8B količino pogosto zapiše med cene. 27B se v tem preizkusu
ni zmotil.

**Dolge tabele.** 8B je pri dveh od petih dobavnic na dveh straneh izpustil ali
pomešal vrstice. 27B jih je prebral pravilno.

**Hitrost.** 27B ne gre v celoti na grafično kartico, zato ga upočasni tudi
procesor. Na kartici z več pomnilnika bi bil hitrejši.

## Kdaj izbrati katerega

| Primer | Model |
|---|---|
| preproste dobavnice znanih dobaviteljev | 8B |
| hitri preizkusi in demo | 8B |
| računalnik z manj pomnilnika | 8B |
| nove ali neobičajne oblike | 27B |
| dolge tabele ali tabele brez cen | 27B |
| če je ročni pregled dražji od nekaj sekund čakanja | 27B |

## Izbira v programu

Program uporablja model, ki ga izbere uporabnik. Sam ga nikoli ne zamenja.

```powershell
.\.venv\Scripts\python.exe -m inboxsumm model        # pokaže izbrani model
.\.venv\Scripts\python.exe -m inboxsumm model 27b    # izbere 27B za vse naslednje zagone
.\.venv\Scripts\python.exe -m inboxsumm model 8b     # nazaj na 8B
```

Samo za en zagon se ukazu `run` doda `--model 8b` ali `--model 27b`. Dobavnice,
ki so že v bazi, se preskočijo. Za ponovno branje z drugim modelom je potrebna
druga baza (`--db`).

## Omejitve primerjave

- Dobavnice so izmišljene in imajo deset oblik. Pravih dobavnic še nismo preizkusili.
- Navodila in preverjanja so nastala ob delu z 8B, za 27B niso bila prilagojena.
- 27B je bil izmerjen enkrat. 8B je v dveh celotnih meritvah dal enak rezultat, pri ločenem branju dobavnice `h02` pa nekoliko drugačnega. Majhne razlike med zagoni so torej mogoče.
- Časi veljajo za ta računalnik.

Podrobni rezultati so v `docs/results/`: `final-*-new.txt` za 8B in
`final-*-qwen3.8-27b.txt` za 27B. Testni nabor se ponovno ustvari s semenoma 501
(`tools/make_samples.py`) in 502 (`tools/make_hard_samples.py`).
