# Zavi • Agrar pilot

Quva hududi yoki kiritilgan koordinatalar bo‘yicha Sentinel‑2 L2A kadrlarini Copernicus STAC katalogidan qidiradi. Sana, kadr identifikatori va butun kadrning bulut foizini ko‘rsatadi. Namuna koordinatalari aniq xo‘jalik chegarasi emas. Bulut foizi dalaniki emas. Prototip rasmlarni yuklamaydi, NDVI hisoblamaydi va Telegram xabarlarini yubormaydi.

## Sinash

Python 3.10+; qo‘shimcha paket yoki Copernicus kaliti kerak emas.

```bash
cd agrar
python3 -m unittest -v
python3 serve.py
```

Brauzerda `http://127.0.0.1:8084` ni oching. Quva namunasi tayyor turadi; **Kadrlarni qidirish** tugmasini bosing. Sog‘lomlik: `GET /health`. Bu manzil faqat mahalliy tarmoq interfeysida ishlaydi, ochiq veb-server emas.

## Contabo’da laboratoriya xizmatiga tegmasdan ishga tushirish

SSH orqali alohida, root bo‘lmagan xizmat hisobi bilan kiring. Avval 8084-port bo‘shligini va Python 3.10+ borligini tekshiring. Laboratoriya kodi va xizmatini tahrirlamang. Yangi papkaga klonlang:

```bash
git clone --branch zavi-agro-mvp --single-branch https://github.com/techjadid2-debug/zavi-telegram-bot.git zavi-agro
cd zavi-agro/agrar
python3 -m unittest -v
python3 serve.py --port 8084
```

Boshqa terminalda `curl --fail http://127.0.0.1:8084/health` va jonli qidiruvni ishga tushiring:

```bash
curl --fail 'http://127.0.0.1:8084/api/scenes?bbox=72.04,40.51,72.08,40.55&start=2026-11-12&end=2026-12-12'
```

Xususiy ko‘rish uchun ish kompyuteridan `ssh -N -L 8084:127.0.0.1:8084 USER@SERVER`, so‘ng `http://127.0.0.1:8084`. Doimiy ishga tushirish uchun shu papkani boshqaradigan alohida `zavi-agro.service` yaratiladi. Ommaga chiqarish alohida kirish nazorati va HTTPS talab qiladi; 8084-portni tashqi tarmoqqa ochmang.

Manba: https://documentation.dataspace.copernicus.eu/APIs/STAC.html

`zavi-agro.service` shu alohida xizmat uchun namuna: kod `/opt/zavi-agro/agrar` da bo‘lsa, administrator unitni `/etc/systemd/system/zavi-agro.service` sifatida o‘rnatadi. Port va katalogni tekshirgandan keyin `systemctl daemon-reload`, `systemctl enable --now zavi-agro`; qaytarish uchun `systemctl disable --now zavi-agro`. Laboratoriya xizmatiga tegish shart emas.
