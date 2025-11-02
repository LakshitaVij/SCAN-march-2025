import os
import glob
from fpdf import FPDF

def generate_dashboard_pdf(name, age, plots_dir="Plots", output_dir="Dashboards"):
    """
    Generates a PDF dashboard containing all .png images from plots_dir.
    The PDF is saved to output_dir under the file name '{name}_dashboard.pdf'.
    """
    os.makedirs(output_dir, exist_ok=True)
    image_files = sorted(glob.glob(os.path.join(plots_dir, "*.png")))

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Cover page
    pdf.add_page()
    pdf.set_font("Arial", "B", 18)
    pdf.cell(0, 12, f"Report for: {name}", ln=True, align="C")
    pdf.ln(4)
    pdf.set_font("Arial", "", 14)
    pdf.cell(0, 10, f"Age: {age}", ln=True, align="C")

    # One image per page
    pdf.set_font("Arial", "", 12)
    for img_path in image_files:
        pdf.add_page()
        title = os.path.basename(img_path)
        pdf.cell(0, 10, title, ln=True, align="L")
        # Preserve aspect ratio: fit width to (page_width − margins)
        page_w = pdf.w - 2 * pdf.l_margin
        pdf.image(img_path, x=pdf.l_margin, y=pdf.get_y()+4, w=page_w)

    output_file = os.path.join(output_dir, f"{name}_dashboard.pdf")
    pdf.output(output_file)
    print(f"📊 Dashboard saved to: {output_file}")


if __name__ == "__main__":
    # Simple CLI fallback, but in practice you'll have `name, age` already
    user_name = input("Enter name for the dashboard: ").strip() or "Unknown"
    user_age  = input("Enter age: ").strip()  or "N/A"
    generate_dashboard_pdf(user_name, user_age)
