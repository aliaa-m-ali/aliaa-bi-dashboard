# دليل الرفع على GitHub والنشر على Streamlit Cloud

الدليل ده ماشي خطوة خطوة، من غير ما تحتاجي terminal. لو حابة تستخدمي الأوامر، في آخر الدليل قسم صغير للـ git.

---

## 0) قبل ما نبدأ — الملفات اللي معاكي

```
bidm-bi-app/
├── app.py
├── requirements.txt
├── .gitignore
├── .streamlit/config.toml
├── data/sales_fact.csv
├── data/orders.csv
├── scripts/prepare_data.py
├── screenshots/  (الصور)
├── README.md
├── GUIDE_AR.md
└── SHARH_AR.md
```

نزّلي الـ ZIP وفكّيه على جهازك. مهم جدًا إن الشكل يفضل زي ما هو: `app.py` في **جذر** الفولدر، وفولدر `data` جواه الملفين.

---

## 1) تجربة المشروع على جهازك (اختياري بس مفيد)

1. نزّلي Python من python.org وثبّتيه (أي نسخة 3.10 أو أحدث).
2. افتحي الـ Command Prompt / Terminal جوه فولدر المشروع.
3. اكتبي:

```bash
python -m venv .venv
.venv\Scripts\activate        # على ويندوز
pip install -r requirements.txt
streamlit run app.py
```

هيفتح المتصفح على `http://localhost:8501`. لو ظهرتلك الصفحة بالـ KPIs والرسومات يبقى كل حاجة تمام.

---

## 2) إنشاء حساب GitHub

1. ادخلي على <https://github.com> واضغطي **Sign up**.
2. إيميلك + باسورد + اسم مستخدم (خليه بالانجليزي وبسيط، ده هيظهر في اللينك بتاعك).
3. فعّلي الإيميل من الرسالة اللي هتجيلك.

---

## 3) عمل Repository جديد

1. من الصفحة الرئيسية اضغطي على الزرار الأخضر **New** (أو من `+` فوق → **New repository**).
2. **Repository name:** `bidm-bi-app`
3. **Description:** `Interactive BI dashboard — Streamlit + Plotly`
4. اختاري **Public** (مهم: Streamlit Cloud المجاني بيقرأ من repos عامة).
5. سيبّي `Add a README file` **فاضي** (عندنا README جاهز).
6. اضغطي **Create repository**.

---

## 4) رفع الملفات (من غير أوامر)

1. في صفحة الـ repo الفاضية، اضغطي على **uploading an existing file**.
2. افتحي فولدر المشروع على جهازك، وحددي **كل الملفات والفولدرات**:
   - `app.py`
   - `requirements.txt`
   - `.gitignore`
   - فولدر `.streamlit` (بما فيه `config.toml`)
   - فولدر `data` (بما فيه `sales_fact.csv` و `orders.csv`)
   - فولدر `scripts`
   - فولدر `screenshots`
   - `README.md` و `GUIDE_AR.md` و `SHARH_AR.md`
3. اسحبيها (drag & drop) على صفحة GitHub.
4. استني لما الملفات تخلص رفع، وبعدين في خانة **Commit changes** اكتبي:
   `feat: launch interactive retail BI dashboard`
5. اضغطي **Commit changes**.

**ملاحظات مهمة:**
- لو `.gitignore` أو فولدر `.streamlit` مش ظاهر عندك في الملفات المخفية: على ويندوز من View → فعّلي **Hidden items**، وعلى ماك اضغطي `Cmd + Shift + .`
- لو دراج أند دروب مش رفع الفولدرات: اعمليها فولدر فولدر. افتحي `data` في الـ repo → **Add file → Upload files** → ارفعي الملفين.
- تأكدي إن `data` مرفوع فعلًا، لأن التطبيق بيقرأ منه. لو ناقص هيديكي `FileNotFoundError`.
- ملفات الـ CSV حجمها ~8 ميجا، GitHub بيقبلها عادي.

---

## 5) النشر على Streamlit Community Cloud

1. ادخلي على <https://share.streamlit.io>
2. اضغطي **Continue with GitHub** ووافقي على الصلاحيات.
3. اضغطي **Create app** (أو **New app**).
4. املأي:
   - **Repository:** `your-username/bidm-bi-app`
   - **Branch:** `main`
   - **Main file path:** `app.py`
5. اضغطي **Deploy**.

أول مرة بتاخد من دقيقة لـ 5 دقايق (بتثبّت المكتبات). أول ما تخلص هيظهرلك لينك شكله:

```
https://bidm-bi-app-xxxxxx.streamlit.app
```

انسخي اللينك ده، وهنستخدمه في الخطوة اللي بعدها.

**لو ظهر خطأ:**
- `ModuleNotFoundError` → تأكدي إن `requirements.txt` في جذر الـ repo.
- `FileNotFoundError: data/sales_fact.csv` → فولدر `data` مش مرفوع أو الأسماء اتغيرت.
- التطبيق بينام بعد فترة خمول، أول فتحة بتاخد ثواني وبعدها بيصحى لوحده.

---

## 6) تحديث الـ README باللينك والصور

1. في الـ repo اضغطي على `README.md` → أيقونة القلم ✏️.
2. في أول الملف بدّلي:

```
**Live app:** `https://<your-app-name>.streamlit.app`
```

باللينك بتاعك الحقيقي.

3. Images موجودة بالفعل في `screenshots/` والـ README بيشاور عليها. لو عملتي صور جديدة بنفس الأسماء، مش محتاجة تغيري حاجة.
4. **Commit changes** برسالة: `docs: add live app URL`.

---

## 7) أي تعديل بعد كده

أي تغيير تعمليه في الكود وترفعيه على GitHub، Streamlit Cloud بيحدّث التطبيق **لوحده** في خلال ثواني. دي فكرة الـ CI/CD اللي في السلايدز.

---

## 8) (اختياري) الرفع بالأوامر

لو مرتاحة للـ terminal:

```bash
git init
git branch -M main
git add .
git status                    # اتأكدي إن .venv مش موجود في القائمة
git commit -m "feat: launch interactive retail BI dashboard"
git remote add origin https://github.com/<username>/bidm-bi-app.git
git push -u origin main
```

---

## 9) تشيك ليست قبل التسليم

- [ ] التطبيق بيفتح من اللينك على الموبايل واللاب توب.
- [ ] الفلاتر الخمسة شغالة والـ KPIs بتتغير معاها.
- [ ] الـ README فيه اللينك + الصور + التوصيات التلاتة.
- [ ] مفيش `.venv` ولا `secrets` مرفوعين على GitHub.
- [ ] الـ repo عام (Public) والكود كله مرفوع.
- [ ] مكتوب في الـ README إن الداتا من UCI وبترخيص CC BY 4.0.
