from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
import os
import subprocess
import tempfile
import shutil
import re
from services.ai_guardian import AIGuardian

router = APIRouter()
ai_guardian = AIGuardian()

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for LaTeX by removing problematic characters."""
    # Replace spaces and other problematic characters with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9._-]', '_', filename)
    return sanitized

@router.post("")
async def compile_latex(
    latex_content: str = Form(...),
    images: list[UploadFile] = File(None)
):
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"Working in temp directory: {temp_dir}")

            # Process images and replace placeholders
            processed_content = await process_images_in_content(latex_content, images, temp_dir)

            # Write main.tex
            main_tex_path = os.path.join(temp_dir, "main.tex")
            with open(main_tex_path, "w", encoding="utf-8") as f:
                f.write(processed_content)

            print("--- Final LaTeX Content Sent to Compiler ---")
            print(processed_content)
            print("------------------------------------------")

            # List files in temp directory for debugging
            print("Files in temp directory:")
            for root, dirs, files in os.walk(temp_dir):
                for file in files:
                    print(f"  - {os.path.join(root, file)}")

            # Compile LaTeX (run twice for references/tables of contents)
            pdf_path = os.path.join(temp_dir, "main.pdf")
            success, log_output = compile_latex_document(temp_dir, "main.tex")

            if success and os.path.exists(pdf_path):
                print(f"PDF created successfully: {pdf_path}")
                with open(pdf_path, "rb") as pdf_file:
                    pdf_content = pdf_file.read()
                return Response(
                    content=pdf_content,
                    media_type="application/pdf",
                    headers={"Content-Disposition": "inline; filename=document.pdf"}
                )
            else:
                print("Compilation failed.")
                ai_suggestion = ai_guardian.analyze_error(log_output, latex_content)
                raise HTTPException(
                    status_code=422,
                    detail={
                        "error": "Compilation failed",
                        "log": log_output,
                        "ai_suggestion": ai_suggestion
                    }
                )

    except HTTPException:
        raise
    except Exception as e:
        print(f"An unexpected error occurred: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

async def process_images_in_content(content: str, images: list[UploadFile], temp_dir: str) -> str:
    """Saves uploaded images and replaces special placeholders in the LaTeX content."""
    processed_content = content
    original_to_sanitized_map = {}

    # 1. Save all uploaded images with sanitized filenames
    if images:
        image_dir = os.path.join(temp_dir, "images")
        os.makedirs(image_dir, exist_ok=True)
        print(f"Created image directory: {image_dir}")

        for image in images:
            sanitized_name = sanitize_filename(image.filename)
            original_to_sanitized_map[image.filename] = sanitized_name
            image_path = os.path.join(image_dir, sanitized_name)
            
            with open(image_path, "wb") as f:
                file_content = await image.read()
                f.write(file_content)
            print(f"Saved image: '{image.filename}' as '{sanitized_name}'")

    # 2. Define the correct regex and the replacement logic
    #    THIS IS THE CORE FIX. The pattern now correctly captures all parts.
    placeholder_pattern = re.compile(r"%%INSERT_IMAGE:\s*([^|]+?)\|size=([^|]+?)\|caption=(.*?)%%")

    def replacer(match):
        original_filename = match.group(1).strip()
        size = match.group(2).strip()
        caption = match.group(3).strip()

        print(f"Found placeholder for '{original_filename}' with size '{size}' and caption '{caption}'")

        # Use the sanitized filename for the LaTeX command
        sanitized_filename = original_to_sanitized_map.get(original_filename)
        
        if not sanitized_filename:
            print(f"  -> WARNING: Could not find a saved image for '{original_filename}'.")
            return f"\\textbf{{[Image '{original_filename}' not found]}}"

        if caption:
            # Create a figure environment if a caption is provided
            replacement = (
                f"\\begin{{figure}}[h!]\n"
                f"    \\centering\n"
                f"    \\includegraphics[width={size}\\textwidth]{{images/{sanitized_filename}}}\n"
                f"    \\caption{{{caption}}}\n"
                f"\\end{{figure}}"
            )
        else:
            # Just insert the image otherwise
            replacement = f"\\includegraphics[width={size}\\textwidth]{{images/{sanitized_filename}}}"
        
        print(f"  -> Replacing with: {replacement}")
        return replacement

    # 3. Perform the substitution
    processed_content = placeholder_pattern.sub(replacer, processed_content)
    
    return processed_content

def compile_latex_document(work_dir: str, tex_file: str) -> tuple[bool, str]:
    """Compiles the LaTeX document twice to resolve references."""
    log_output = ""
    for i in range(2):  # Run twice for cross-references, TOC, etc.
        print(f"Starting LaTeX compilation pass {i+1}...")
        try:
            result = subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-output-directory", work_dir, tex_file],
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=30
            )
            log_output += f"--- PASS {i+1} ---\n{result.stdout}\n{result.stderr}\n"
            print(f"Pass {i+1} finished with code {result.returncode}.")

        except subprocess.TimeoutExpired:
            return False, "Compilation timed out after 30 seconds."
        except Exception as e:
            return False, f"An exception occurred during compilation: {str(e)}"
    
    # Check if the PDF was successfully created
    pdf_path = os.path.join(work_dir, tex_file.replace('.tex', '.pdf'))
    success = os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0
    
    return success, log_output