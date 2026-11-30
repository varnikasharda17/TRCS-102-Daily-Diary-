import sys, shutil, tempfile, unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from docx import Document
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
from PyPDF2 import PdfReader
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import engine

SPAM = "Congratulations! You won a FREE prize. Claim your cash reward now! Text WIN today."
HAM = "Hi, can we meet for lunch tomorrow? Let me know if you are free after class. Thanks."

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.vectorizer = engine.load_model()

    def scan(self, body):
        return engine.scan(body, "", "", "Test", self.model, self.vectorizer)

    def test_model_and_exports(self):
        for message, expected in [(SPAM, True), (HAM, False)]:
            record = self.scan(message)
            print("Fitted model:", record["spam"], round(record["risk"], 2))
            self.assertEqual(record["spam"], expected)
            self.assertAlmostEqual(sum(v for _, v in record["features"]) + record["intercept"], record["log_odds"])
            self.assertIn(record["id"], engine.report(record))
            pdf = PdfReader(BytesIO(engine.pdf_report(record)))
            self.assertIn(record["id"], pdf.pages[0].extract_text())
        self.assertNotIn("win", engine.find_suspicious_phrases("window"))

    def test_inputs(self):
        for body in ("", "12345 !", "zzzzzzzzqqqqqqqq"):
            with self.assertRaises(ValueError):
                self.scan(body)
        self.assertEqual(engine.extract("note.txt", HAM.encode("utf-16")), HAM)
        self.assertEqual(engine.extract("note.txt", HAM.encode()), HAM)
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", size=12)
        pdf.cell(text=HAM)
        self.assertIn(HAM, engine.extract("note.pdf", bytes(pdf.output())))
        doc = Document()
        doc.add_paragraph(HAM)
        doc.add_table(1, 1).cell(0, 0).text = "Table text"
        buffer = BytesIO()
        doc.save(buffer)
        self.assertEqual(engine.extract("note.docx", buffer.getvalue()), HAM + "\nTable text")
        with self.assertRaises(Exception):
            engine.extract("invalid.pdf", b"invalid pdf")
        with self.assertRaises(ValueError):
            engine.extract("empty.txt", b"")

    def test_ocr(self):
        if not engine._locate_tesseract():
            self.skipTest("Tesseract executable unavailable")
        image = Image.new("RGB", (1000, 130), "white")
        font = ImageFont.truetype("arial.ttf", 38)
        ImageDraw.Draw(image).text((25, 25), "Meeting tomorrow at noon", font=font, fill="black")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        self.assertIn("Meeting tomorrow at noon", engine.extract("image.png", buffer.getvalue()))
        with patch.object(engine, "_locate_tesseract", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Tesseract"):
                engine.extract("image.png", buffer.getvalue())

    def test_missing_resources(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(engine, "__file__", str(Path(folder) / "engine.py")):
                with self.assertRaises(FileNotFoundError):
                    engine.load_model()
        with patch.object(engine, "word_tokenize", side_effect=LookupError):
            with self.assertRaises(LookupError):
                self.scan(HAM)

    def test_streamlit_session(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        self.assertFalse(app.exception)

        def click(label):
            matches = [b for b in app.button if b.label == label]
            element = next((b for b in matches if b.key == "scan_submit"), matches[0])
            element.click().run()
            self.assertFalse(app.exception)

        for page in ("Results", "AI Insights", "Scan History", "Compare", "About", "Home"):
            click(page)

        click("Scan an Email")
        click("Scan Email")
        self.assertIn("Enter a message", app.error[0].value)
        app.text_input(key="compose_sender").input("not-an-email").run()
        self.assertIn("Check the sender format", app.warning[0].value)
        app.text_area[0].input(SPAM).run()
        app.toggle[0].set_value(True).run()
        self.assertEqual(app.text_area[0].value, SPAM)
        self.assertTrue(any("color-scheme:dark" in el.proto.body for el in app.get("html")))
        click("Scan Email")
        self.assertTrue(app.session_state["selected"]["spam"])
        self.assertEqual(len(app.get("download_button")), 2)
        app.toggle[0].set_value(False).run()
        self.assertEqual(len(app.session_state["history"]), 1)
        self.assertTrue(app.session_state["selected"]["spam"])
        click("Explore model contributions")
        self.assertTrue(any("log-odds" in el.proto.body for el in app.get("html")))
        click("Open full report")
        click("Edit and rescan")
        self.assertEqual(app.text_area[0].value, SPAM)
        app.text_area[0].input("Edited text").run()
        click("Clear draft")
        self.assertEqual(app.text_area[0].value, "")
        for label in ("Spam | Prize alert", "Promotional | Weekend offer", "Suspicious | Account review", "Safe | Lunch plans"):
            app.selectbox[0].select(label).run()
            click("Load sample")
            self.assertTrue(app.text_area[0].value)
            self.assertTrue(any(app.text_area[0].value in el.proto.body for el in app.get("html")))
        click("Scan Email")
        self.assertFalse(app.session_state["selected"]["spam"])
        self.assertEqual(len(app.session_state["history"]), 2)
        click("Compare")
        self.assertEqual(len([b for b in app.button if b.label == "Open full report"]), 2)
        app.selectbox[1].select(app.selectbox[0].options[0]).run()
        self.assertIn("different review", app.info[0].value)
        click("Home")
        self.assertTrue(any("donut" in el.proto.body and "2<small>" in el.proto.body for el in app.get("html") if "<style>" not in el.proto.body))
        click("Scan History")
        app.selectbox(key="history_status").select("Spam").run()
        self.assertEqual(len([b for b in app.button if b.label == "Open"]), 1)
        click("Open")
        self.assertTrue(app.session_state["selected"]["spam"])
        click("Scan History")
        app.text_input(key="history_search").input("no match").run()
        self.assertIn("No reviews match", app.info[0].value)
        app.text_input(key="history_search").input("").run()
        app.selectbox(key="history_status").select("All").run()
        app.selectbox(key="history_sort").select("Oldest first").run()
        app.selectbox(key="history_day").select(app.selectbox(key="history_day").options[1]).run()
        self.assertFalse(app.exception)
        click("Clear history")
        click("Cancel")
        self.assertEqual(len(app.session_state["history"]), 2)
        click("Clear history")
        click("Confirm clear")
        self.assertEqual(app.session_state["history"], [])

    def test_upload_callback(self):
        from types import SimpleNamespace

        upload = SimpleNamespace(name="demo.txt", getvalue=lambda: HAM.encode())
        with patch("streamlit.file_uploader", return_value=upload):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
            app.button(key="nav_Scan Email").click().run()
            next(b for b in app.button if b.label == "Extract into composer").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.text_area[0].value, HAM)
            app.button(key="scan_submit").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["selected"]["source"], "demo.txt")

    def test_screening_labels_and_reader(self):
        from presentation import status, reader

        self.assertEqual(status(self.scan(SPAM)), "Spam")
        safe = self.scan("Hi, can we meet for lunch tomorrow? Thanks.")
        self.assertEqual(status(safe), "Safe")
        suspicious = {**safe, "signals": ["Urgency detected"]}
        self.assertEqual(status(suspicious), "Suspicious")
        self.assertIn("&lt;script&gt;", reader("", "", "<script>"))
        self.assertTrue(any(item["hits"] for item in engine.compute_threat_categories("Open update.exe")))

    def test_mail_buddy_titles_and_both_themes(self):
        from buddy import answer, scan_context
        from presentation import review_title

        sample = engine.scan("From: Office\nSubject: Internal Assessment Schedule\n\nHello students, please review the schedule tomorrow.", "", "", "Test", self.model, self.vectorizer)
        self.assertEqual(review_title(sample), "Internal Assessment Schedule")
        self.assertEqual(review_title({**sample, "body": "From: Office\nHello team"}), "Hello team")
        context = scan_context(sample)
        self.assertTrue({"body", "sender", "subject", "scan_text"}.isdisjoint(context))
        self.assertIn(f'{sample["risk"]:.1f}%', answer("Explain this result", context))
        self.assertIn("multifactor", answer("How can I protect my email account?"))

        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        app.text_area(key="compose_body").input(sample["body"]).run()
        app.button(key="scan_submit").click().run()
        self.assertFalse(app.exception)
        next(b for b in app.button if b.label == "Ask Mail Buddy about this scan").click().run()
        app.button(key="buddy_prompt_0").click().run()
        self.assertTrue(any(f'{sample["risk"]:.1f}%' in e.proto.body for e in app.get("html")))
        app.text_input(key="buddy_question").input("What does TF-IDF mean?")
        next(b for b in app.button if b.label == "Send").click().run()
        self.assertIn("training documents", app.session_state["buddy_messages"][-1][1])
        app.button(key="nav_Home").click().run()
        app.text_area(key="compose_body").input(SPAM).run()
        app.button(key="scan_submit").click().run()
        self.assertEqual(len(app.session_state["history"]), 2)
        for dark in (False, True):
            app.toggle[0].set_value(dark).run()
            for page in ("Home", "Scan Email", "Results", "AI Insights", "Scan History", "Compare", "Mail Buddy", "About"):
                app.button(key=f"nav_{page}").click().run()
                self.assertFalse(app.exception, (page, dark))
                scheme = "dark" if dark else "light"
                self.assertTrue(any(f"color-scheme:{scheme}" in e.proto.body and "--wallpaper:url" in e.proto.body for e in app.get("html")))
        app.button(key="nav_Mail Buddy").click().run()
        next(b for b in app.button if b.label == "Clear chat and scan context").click().run()
        self.assertEqual(app.session_state["buddy_messages"], [])
        self.assertIsNone(app.session_state["buddy_context"])

    def test_mail_buddy_intents_and_followups(self):
        from buddy import FALLBACK, respond, scan_context

        record = engine.scan(SPAM, "Prize notification", "", "Test", self.model, self.vectorizer)
        context = scan_context(record)
        questions = {
            "Explain this result.": "explain",
            "Should I reply to this email?": "reply",
            "Is this email safe?": "safety",
            "Why was this email marked as spam?": "explain",
            "What are the suspicious words?": "warnings",
            "What should I do next?": "next",
            "Draft a professional reply.": "draft",
            "What is phishing?": "education",
            "What does 76.6% spam probability mean?": "probability",
            "Should I click the link?": "link",
            "Can I trust this sender?": "trust",
            "Should I open it?": "safety",
            "What would be an appropriate reply?": "draft",
            "Is this a scam?": "safety",
            "Explain the result in simple words.": "explain",
        }
        answers = []
        previous = ""
        for question, intent in questions.items():
            with self.subTest(question=question):
                answer = respond(question, context, previous)
                self.assertEqual(answer.intent, intent)
                self.assertNotEqual(answer.text, FALLBACK)
                answers.append(answer.text)
                previous = answer.intent
        self.assertGreaterEqual(len(set(answers)), 9)
        self.assertIn("sender address", respond("Can I trust this sender?", context).text)
        self.assertIn("76.6%", respond("What does 76.6% spam probability mean?", context).text)
        self.assertEqual(respond("Why?", context, "reply").intent, "reply")
        self.assertIn("No scan", respond("Is it safe?").text)
        self.assertIn("General reply template", respond("Draft a professional reply.", {**context, "body_available": False}).text)
        meeting = scan_context({**record, "body": "Can we schedule a meeting?"})
        self.assertIn("[date]", respond("Draft a professional reply", meeting).draft)
        self.assertIn("have to decline", respond("Draft a polite refusal reply", meeting).draft)
        self.assertIn("role details", respond("Draft an internship reply").draft)
        self.assertIn("clarify", respond("Request clarification").draft)
        self.assertIn("received", respond("General acknowledgement").draft)
        self.assertEqual(respond("   ").text, "")
        self.assertEqual(respond("Weather forecast").text, FALLBACK)

    def test_mail_buddy_latest_scan_and_clear(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        app.button(key="nav_Mail Buddy").click().run()
        self.assertTrue(any("No scan attached" in c.value for c in app.caption))
        app.button(key="nav_Home").click().run()
        app.text_area(key="compose_body").input(SPAM).run()
        app.button(key="scan_submit").click().run()
        app.button(key="nav_Mail Buddy").click().run()
        app.button(key="buddy_prompt_0").click().run()
        self.assertIn("predicted Spam", app.session_state["buddy_messages"][-1][1])
        app.button(key="nav_Results").click().run()
        app.button(key="result_buddy_1").click().run()
        self.assertIn("Hold off replying", app.session_state["buddy_messages"][-1][1])
        app.text_input(key="buddy_question").input("Draft a professional reply")
        next(b for b in app.button if b.label == "Send").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Copy Reply" in e.proto.body for e in app.get("html")))
        app.toggle[0].set_value(True).run()
        self.assertTrue(any("Copy Reply" in e.proto.body for e in app.get("html")))
        next(b for b in app.button if b.label == "Clear chat and scan context").click().run()
        self.assertEqual(app.session_state["buddy_messages"], [])
        self.assertTrue(any("No scan attached" in c.value for c in app.caption))

    def test_results_preview_theme_contrast(self):
        from html import escape
        from presentation import PALETTES, TOKENS, SURFACE_TOKENS, THEME_SURFACES

        def luminance(color):
            rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
            return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        body = HAM + "\n\n" + "A long paragraph for the preview. " * 10
        app.text_area(key="compose_body").input(body).run()
        app.button(key="scan_submit").click().run()
        for dark in (False, True):
            tokens = dict(zip(TOKENS, PALETTES[dark].split()))
            tokens.update(zip(SURFACE_TOKENS, THEME_SURFACES[dark]))
            pairs = [("ink", surface) for surface in ("bg", "sidebar", "paper", "field", "scan-panel", "code-panel",
                                                      "button-bg", "blush", "sage", "gold", "lavender")]
            pairs.extend([("on-accent", "accent"), ("muted", "field"), ("secondary", "paper"),
                          ("secondary", "bg"), ("muted", "blush"), ("muted", "lavender")])
            for text, surface in pairs:
                a, b = sorted((luminance(tokens[text]), luminance(tokens[surface])))
                self.assertGreaterEqual((b + 0.05) / (a + 0.05), 4.5, (dark, text, surface))
            app.toggle[0].set_value(dark).run()
            self.assertFalse(app.exception)
            markup = [el.proto.body for el in app.get("html")]
            self.assertTrue(any(f"<code>{escape(body)}</code>" in item for item in markup))
            self.assertTrue(any(f"<code>{escape(engine.preprocess_text(body))}</code>" in item for item in markup))
            theme = next(el.proto.body for el in app.get("html") if el.proto.body.startswith("<style>"))
            self.assertIn(f'--scan-panel:{tokens["scan-panel"]}', theme)
            self.assertTrue(any('class="guidance-link"' in item for item in markup))
            self.assertTrue(app.checkbox)
            self.assertEqual(len(app.get("download_button")), 2)

    def test_advanced_workflow(self):
        from desk_features import SAMPLES, analyze_links, analytics

        findings = dict(analyze_links("[https://college.example](https://192.0.2.1/path) https://bit.ly/example https://name@domain.example/"))
        self.assertIn("IP address used as host", findings["https://192.0.2.1/path"])
        self.assertIn("Displayed URL host differs from destination host", findings["https://192.0.2.1/path"])
        self.assertIn("Known link shortener", findings["https://bit.ly/example"])
        self.assertIn("URL contains user-information before the host", findings["https://name@domain.example/"])
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        for sample in SAMPLES:
            app.button(key="nav_Playground").click().run()
            app.selectbox(key="playground_sample").select(sample.subject).run()
            next(button for button in app.button if button.label == "Load Sample & Scan").click().run()
            self.assertFalse(app.exception)
            actual = app.session_state["selected"]
            expected = engine.scan(sample.body, sample.subject, sample.sender, "Test", self.model, self.vectorizer)
            self.assertAlmostEqual(actual["risk"], expected["risk"])
            self.assertEqual(actual["spam"], expected["spam"])
            self.assertEqual(actual["sample_category"], sample.category)
        app.button(key="report_generate").click().run()
        first = app.session_state["report_reply"][3]
        app.button(key="report_generate").click().run()
        self.assertNotEqual(first, app.session_state["report_reply"][3])
        self.assertTrue(any("Copy Reply" in element.proto.body for element in app.get("html")))
        personal = next(record for record in app.session_state["history"] if record["subject"] == "Update your student profile")
        app.button(key="nav_Scan History").click().run()
        app.button(key=f'open_{personal["id"]}').click().run()
        next(button for button in app.button if button.label == "Ask Mail Buddy about this scan").click().run()
        app.radio(key="buddy_mode").set_value("Protect").run()
        app.button(key="buddy_prompt_1").click().run()
        self.assertIn("requests personal information", app.session_state["buddy_messages"][-1][1])
        for dark in (True, False):
            app.toggle[0].set_value(dark).run()
            for page in ("Playground", "Analytics", "Quiz", "Safety Centre", "Learning Centre"):
                app.button(key=f"nav_{page}").click().run()
                self.assertFalse(app.exception)
        app.button(key="nav_Analytics").click().run()
        _, average, _ = analytics(app.session_state["history"])
        self.assertEqual(app.metric[0].value, str(len(SAMPLES)))
        self.assertEqual(app.metric[3].value, f"{average:.1f}%")
        app.button(key="nav_Quiz").click().run()
        for index, sample in enumerate(SAMPLES):
            app.radio(key="quiz_choice").set_value(sample.category if index else "Routine").run()
            next(button for button in app.button if button.label == "Check answer").click().run()
            self.assertFalse(app.exception)
            next(button for button in app.button if button.label in ("Next email", "Show summary")).click().run()
        self.assertTrue(any(f"{len(SAMPLES) - 1} of {len(SAMPLES)} correct" in element.value for element in app.subheader))
        next(button for button in app.button if button.label == "Restart quiz").click().run()
        self.assertEqual(app.session_state["quiz_answers"], [])

    def test_signature_assets_composer_and_export(self):
        from buddy import respond
        from desk_features import SAMPLES
        from PIL import Image
        from presentation import SAMPLES as original_samples

        self.assertIn("<svg", (ROOT / "logo.svg").read_text(encoding="utf8"))
        for name in ("wallpaper-ivory.png", "wallpaper-plum.png", "favicon.png"):
            with Image.open(ROOT / name) as asset:
                asset.verify()
        self.assertEqual(respond("What is phising?").intent, "education")
        self.assertEqual(respond("Should I open this attachement?").intent, "attachment")
        self.assertEqual(respond("How do I recognise a fake sender?").intent, "trust")
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        app.button(key="nav_Scan Email").click().run()
        labels = [(label, entry) for label, entry in original_samples.items()]
        labels.extend((f"{sample.category} | {sample.subject}", (sample.sender, sample.subject, sample.body)) for sample in SAMPLES)
        for label, (sender, subject, body) in labels:
            app.selectbox(key="composer_sample").select(label).run()
            next(button for button in app.button if button.label == "Load sample").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.text_input(key="compose_sender").value, sender)
            self.assertEqual(app.text_input(key="compose_subject").value, subject)
            self.assertEqual(app.text_area(key="compose_body").value, body)
        record = engine.scan(SPAM, "Example subject", "test@desk.example", "Test", self.model, self.vectorizer)
        report = engine.report(record)
        for label in ("Review priority", "Safety disclaimer", "Model explanation", "Subject | Example subject"):
            self.assertIn(label, report)
        self.assertTrue(engine.pdf_report(record).startswith(b"%PDF"))

    def test_letterpress_composition_and_navigation(self):
        from PIL import Image

        with Image.open(ROOT / "stationery-collage.jpg") as collage:
            self.assertGreater(collage.width, 800)
            self.assertGreater(collage.height, 600)
            collage.verify()
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        pages = ("Home", "Scan Email", "Results", "AI Insights", "Scan History", "Compare",
                 "Analytics", "Mail Buddy", "Playground", "Quiz", "Safety Centre", "Learning Centre", "About")
        for dark in (False, True):
            app.toggle[0].set_value(dark).run()
            for page in pages:
                app.button(key=f"nav_{page}").click().run()
                self.assertFalse(app.exception, (dark, page))
                self.assertEqual(app.session_state["page"], page)
                html = [element.proto.body for element in app.get("html")]
                if page == "Home":
                    self.assertTrue(any('class="letterpress-title"' in block for block in html))
                    self.assertEqual(sum('class="postcard-heading"' in block for block in html), 4)
                    self.assertTrue(app.get("image") or app.get("imgs"))
                else:
                    self.assertTrue(any('<header class="page-title letter-head">' in block for block in html))

    def test_sidebar_navigation_after_theme_switches(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        app.button(key="nav_Scan Email").click().run()
        app.text_area(key="compose_body").input(HAM).run()
        app.button(key="scan_submit").click().run()
        self.assertEqual(app.session_state["page"], "Results")
        for dark in (True, False, True):
            app.toggle[0].set_value(dark).run()
            for page in ("Home", "Scan Email", "Results", "AI Insights", "Scan History", "Compare", "Mail Buddy", "About"):
                app.button(key=f"nav_{page}").click().run()
                self.assertEqual(app.session_state["page"], page)
                self.assertFalse(app.exception, (page, dark))
                app.button(key="nav_Home").click().run()
                self.assertEqual(app.session_state["page"], "Home")
                app.button(key=f"nav_{page}").click().run()
                self.assertEqual(app.session_state["page"], page)
                self.assertFalse(app.exception, (page, dark))

    def test_refined_home_actions(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
        routes = (
            ("Scan an Email", "Scan Email"), ("Try Sample Email", "Playground"),
            ("Open Spam detection", "Scan Email"), ("Open Phishing awareness", "Safety Centre"),
            ("Open Model insights", "AI Insights"), ("Open Mail Buddy", "Mail Buddy"),
            ("Try sample emails", "Playground"), ("View security analytics", "Analytics"),
            ("Take the phishing quiz", "Quiz"), ("Compare reviews", "Compare"),
        )
        for label, page in routes:
            app.button(key="nav_Home").click().run()
            self.assertFalse(any(widget.label == "Open section" for widget in app.radio))
            self.assertTrue(any("Daily safety tip" in block.proto.body for block in app.get("html")))
            next(button for button in app.button if button.label == label).click().run()
            self.assertEqual(app.session_state["page"], page)
            self.assertFalse(app.exception)

    def test_six_messages_and_wrapped_indicators(self):
        cases = [
            ("Internal Assessment Schedule", "Dear students, the internal assessment schedule is ready.\n\nPlease report to your classroom before the examination.\n\nRegards, Department Office.", False),
            ("Lunch tomorrow", "Hi, can we meet for lunch tomorrow? Let me know if you are available after class. Thanks.", False),
            ("Meeting notes", "Hello team, please review the notes from our meeting. I will share the minutes tomorrow. Thanks.", False),
            ("Prize notification", SPAM, True),
            ("Claim your prize", "URGENT! You have won a cash prize of 1000 pounds. Call now to claim your award. Reply WIN to receive your free bonus.", True),
            ("Free ringtone offer", "FREE entry! Text WIN now to claim your cash prize. Reply to this message to collect your award today!", True),
        ]
        for subject, body, expected in cases:
            with self.subTest(subject=subject):
                record = engine.scan(body, subject, "ignored@example.org", "Test", self.model, self.vectorizer)
                raw = subject + "\n" + body
                self.assertEqual(record["scan_text"], raw)
                self.assertAlmostEqual(record["risk"], self.model.predict_proba(self.vectorizer.transform([record["model_input"]]))[0, 1] * 100)
                self.assertEqual(record["categories"], engine.compute_threat_categories(raw))
                print(f'{subject}: {"Spam" if record["spam"] else "Ham"} {record["risk"]:.2f}%')
                self.assertEqual(record["spam"], expected)
        assessment = engine.scan(cases[0][1], cases[0][0], "", "Test", self.model, self.vectorizer)
        self.assertTrue(assessment["features"])
        self.assertTrue(all(category["count"] == 0 for category in assessment["categories"]))
        wrapped = engine.compute_threat_categories("Please verify your\naccount and click\nhere.")
        self.assertIn("verify your account", next(c["hits"] for c in wrapped if c["name"] == "Phishing"))

    def test_screenshot_edit_to_prediction(self):
        from html import escape
        from types import SimpleNamespace

        if not engine._locate_tesseract():
            self.skipTest("Local Tesseract unavailable")
        paragraphs = ("Dear students, the schedule is ready.", "Check your classroom before the test.", "Regards, Department Office.")
        image = Image.new("RGB", (1150, 380), "white")
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype("arial.ttf", 38)
        for index, paragraph in enumerate(paragraphs):
            draw.text((32, 30 + 110 * index), paragraph, font=font, fill="black")
        data = BytesIO()
        image.save(data, format="PNG")
        upload = SimpleNamespace(name="schedule.png", getvalue=data.getvalue)
        vectorizer_type = type(self.vectorizer)
        with patch("streamlit.file_uploader", return_value=upload), patch.object(
            vectorizer_type, "transform", autospec=True, side_effect=vectorizer_type.transform,
        ) as transform:
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25).run()
            app.button(key="nav_Scan Email").click().run()
            next(b for b in app.button if b.label == "Extract into composer").click().run()
            extracted = app.text_area[0].value
            for paragraph in paragraphs:
                self.assertIn(paragraph, extracted)
            edited = extracted + "\n\nKeep the final paragraph for review."
            subject = "Internal Assessment Schedule"
            app.text_input(key="compose_subject").input(subject).run()
            app.text_area[0].input(edited).run()
            self.assertTrue(any("Keep the final paragraph" in e.proto.body for e in app.get("html")))
            app.button(key="scan_submit").click().run()
            self.assertFalse(app.exception)
            result = app.session_state["selected"]
            self.assertEqual(result["scan_text"], subject + "\n" + edited)
            markup = [el.proto.body for el in app.get("html")]
            self.assertTrue(any(f'<code>{escape(result["scan_text"])}</code>' in item for item in markup))
            transform.assert_called_once()
            self.assertEqual(transform.call_args.args[1], [engine.preprocess_text(subject + "\n" + edited)])
            self.assertTrue(any(f'<code>{escape(result["model_input"])}</code>' in item for item in markup))


if __name__ == "__main__":
    unittest.main(verbosity=2)
