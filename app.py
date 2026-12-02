import static_ffmpeg

static_ffmpeg.add_paths()
import glob
import os
import gradio as gr
import yt_dlp

# إنشاء مجلد لحفظ التنزيلات
DOWNLOAD_DIR = os.path.abspath("MHvs94_Downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# دالة لجلب قائمة الملفات المحفوظة
def get_downloaded_files():
    files = glob.glob(os.path.join(DOWNLOAD_DIR, "*"))
    files.sort(key=os.path.getmtime, reverse=True)
    return [os.path.basename(f) for f in files]


# دالة التنزيل مع شريط التقدم
def download_media(url, format_choice, progress=gr.Progress()):
    if not url:
        raise gr.Error("يرجى وضع الرابط أولاً!")

    progress(0, desc="جاري الاتصال بالموقع وفحص الرابط...")

    def progress_hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes", 0)
            if total:
                percent = downloaded / total
                progress(percent, desc=f"جاري التنزيل... {int(percent * 100)}%")
        elif d["status"] == "finished":
            progress(0.95, desc="اكتمل التنزيل، جاري المعالجة...")

    if format_choice == "فيديو (أعلى جودة متاحة)":
        ydl_opts = {
            "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s"),
            "progress_hooks": [progress_hook],
            "noplaylist": True,
        }
    elif format_choice == "فيديو (جودة متوسطة 720p)":
        ydl_opts = {
            "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]",
            "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s"),
            "progress_hooks": [progress_hook],
            "noplaylist": True,
        }
    else:
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s"),
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
            "progress_hooks": [progress_hook],
            "noplaylist": True,
        }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            if format_choice == "صوت فقط (MP3)":
                filename = os.path.splitext(filename)[0] + ".mp3"

        progress(1.0, desc="اكتمل التجهيز!")
        updated_files = get_downloaded_files()
        base_name = os.path.basename(filename)

        return (
            gr.DownloadButton(
                label=f"⬇️ اضغط هنا لحفظ ({base_name}) في جهازك",
                value=filename,
                visible=True,
                variant="primary",
            ),
            gr.Dropdown(choices=updated_files, value=base_name),
            filename,
            gr.DownloadButton(
                label=f"⬇️ حفظ ({base_name}) في جهازك",
                value=filename,
                visible=True,
            ),
            "✅ تم تجهيز الملف! اضغط على الزر بالأسفل لحفظه في جهازك.",
        )

    except Exception as e:
        raise gr.Error(f"حدث خطأ أثناء التنزيل: تأكد من الرابط. ({str(e)})")


# دالة تشغيل وتجهيز ملف من القائمة
def select_file_from_list(filename):
    if not filename:
        return None, gr.DownloadButton(visible=False)
    filepath = os.path.join(DOWNLOAD_DIR, filename)
    if os.path.exists(filepath):
        return filepath, gr.DownloadButton(
            label=f"⬇️ حفظ ({filename}) في جهازك",
            value=filepath,
            visible=True,
        )
    return None, gr.DownloadButton(visible=False)


# دالة حذف ملف
def delete_selected_file(filename):
    if not filename:
        return (
            None,
            gr.Dropdown(choices=get_downloaded_files()),
            gr.DownloadButton(visible=False),
            "⚠️ اختر ملفاً لحذفه أولاً.",
        )

    filepath = os.path.join(DOWNLOAD_DIR, filename)
    if os.path.exists(filepath):
        os.remove(filepath)
        updated_files = get_downloaded_files()
        new_val = updated_files[0] if updated_files else None
        next_file = os.path.join(DOWNLOAD_DIR, new_val) if new_val else None
        btn_update = (
            gr.DownloadButton(
                label=f"⬇️ حفظ ({new_val}) في جهازك",
                value=next_file,
                visible=True,
            )
            if next_file
            else gr.DownloadButton(visible=False)
        )
        return (
            None,
            gr.Dropdown(choices=updated_files, value=new_val),
            btn_update,
            f"🗑️ تم حذف '{filename}' بنجاح.",
        )
    return (
        None,
        gr.Dropdown(choices=get_downloaded_files()),
        gr.DownloadButton(visible=False),
        "❌ الملف غير موجود.",
    )


# تهيئة القائمة عند التشغيل
initial_files = get_downloaded_files()
initial_val = initial_files[0] if initial_files else None
initial_path = os.path.join(DOWNLOAD_DIR, initial_val) if initial_val else None

with gr.Blocks(title="MHvs94 Downloader") as app:
    gr.Markdown("""
    # 🚀 تطبيق MHvs94 للتنزيل الشامل
    **حمل الفيديوهات والصوتيات من جميع المواقع واحفظها على جهازك مباشرة.**
    """)

    with gr.Tabs():
        # التبويب الأول: صفحة التنزيل
        with gr.Tab("⬇️ تنزيل جديد"):
            with gr.Row():
                url_input = gr.Textbox(
                    label="رابط الفيديو",
                    placeholder="الصق الرابط من أي موقع هنا...",
                    scale=3,
                )
                format_dropdown = gr.Dropdown(
                    choices=[
                        "فيديو (أعلى جودة متاحة)",
                        "فيديو (جودة متوسطة 720p)",
                        "صوت فقط (MP3)",
                    ],
                    value="فيديو (أعلى جودة متاحة)",
                    label="صيغة وجودة التنزيل",
                    scale=1,
                )

            download_btn = gr.Button(
                "بدء التنزيل الآن ⚡", variant="primary", size="lg"
            )
            status_text = gr.Markdown("")

            # زر الحفظ المباشر للجهاز
            save_to_pc_btn = gr.DownloadButton(
                label="⬇️ حفظ الملف في جهازك", visible=False, size="lg"
            )

        # التبويب الثاني: صفحة التنزيلات المحفوظة
        with gr.Tab("📂 التنزيلات المحفوظة والمشغل"):
            with gr.Row():
                files_dropdown = gr.Dropdown(
                    choices=initial_files,
                    value=initial_val,
                    label="اختر ملفاً من تنزيلاتك",
                    interactive=True,
                    scale=3,
                )
                play_btn = gr.Button("▶️ تشغيل", variant="primary", scale=1)
                refresh_btn = gr.Button("🔄 تحديث", scale=1)
                delete_btn = gr.Button("🗑️ حذف", variant="stop", scale=1)

            # زر تحميل إضافي داخل صفحة المحفوظات
            list_download_btn = gr.DownloadButton(
                label=f"⬇️ حفظ ({initial_val}) في جهازك"
                if initial_val
                else "⬇️ حفظ في جهازك",
                value=initial_path,
                visible=bool(initial_path),
                variant="secondary",
            )

            manage_status = gr.Markdown("")
            media_player = gr.Video(
                value=None, label="مشغل الميديا", interactive=False
            )

    # ربط الأزرار بالدوال
    download_btn.click(
        fn=download_media,
        inputs=[url_input, format_dropdown],
        outputs=[
            save_to_pc_btn,
            files_dropdown,
            media_player,
            list_download_btn,
            status_text,
        ],
    )

    files_dropdown.change(
        fn=select_file_from_list,
        inputs=[files_dropdown],
        outputs=[media_player, list_download_btn],
    )
    play_btn.click(
        fn=select_file_from_list,
        inputs=[files_dropdown],
        outputs=[media_player, list_download_btn],
    )

    refresh_btn.click(
        fn=lambda: gr.Dropdown(choices=get_downloaded_files()),
        outputs=[files_dropdown],
    )

    delete_btn.click(
        fn=delete_selected_file,
        inputs=[files_dropdown],
        outputs=[
            media_player,
            files_dropdown,
            list_download_btn,
            manage_status,
        ],
    )

# تشغيل التطبيق متوافق مع السيرفرات السحابية (Render)
app.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 7860)),
    allowed_paths=[DOWNLOAD_DIR],
    theme=gr.themes.Soft(primary_hue="blue"),
    css="body {direction: rtl; text-align: right;}",
)
