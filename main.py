import argparse
from pathlib import Path

from google import genai
from google.genai import types
from pydantic import BaseModel
from bpmn_export import export_bpmn

class FormField(BaseModel):
    label: str
    key: str
    field_type: str


from typing import Literal

class ProcessNode(BaseModel):
    id: str
    label: str
    kind: Literal[
        "startEvent",
        "endEvent",
        "userTask",
        "serviceTask",
        "exclusiveGateway",
    ]

class ProcessEdge(BaseModel):
    source: str
    target: str
    label: str  # Koşulsuz geçişlerde boş metin

class WorkflowDraft(BaseModel):
    title: str
    form_fields: list[FormField]
    nodes: list[ProcessNode]
    edges: list[ProcessEdge]
    open_questions: list[str]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("flow_dir", type=Path, help="Akışın prompt ve ekran klasörü")
    parser.add_argument("--model", default="gemini-3.5-flash-lite", help="Gemini model ID")
    parser.add_argument("--no-images", action="store_true", help="Send only the prompt")
    args = parser.parse_args()

    flow_dir = args.flow_dir
    if not flow_dir.is_dir():
        parser.error(f"Klasör bulunamadı: {flow_dir}")

    prompt_path = flow_dir / "prompt.txt"
    if not prompt_path.is_file():
        parser.error(f"Prompt dosyası bulunamadı: {prompt_path}")

    screens = [] if args.no_images else sorted(path for path in flow_dir.glob("*.png") if path.is_file())
    if not screens and not args.no_images:
        parser.error(f"Klasörde PNG ekran görüntüsü yok: {flow_dir}")

    content = [prompt_path.read_text(encoding="utf-8")]
    for screen in screens:
        content.append(
            types.Part.from_bytes(data=screen.read_bytes(), mime_type="image/png")
        )

    client = genai.Client()
    response = client.models.generate_content(
        model=args.model,
        contents=content,
        config=types.GenerateContentConfig(
            system_instruction=(
                "Ekranlardan alanları, prompttan süreç adımlarını ve iş kurallarını çıkar. İnsan işlemlerini userTask, sistemin otomatik işlemlerini serviceTask, birbirini dışlayan karar dallarını exclusiveGateway olarak tanımla. "
                "Her adıma benzersiz bir kimlik ver."
                "Geçişleri edges içinde bu kimliklerle bağla ve karar oklarına koşul etiketi ekle."
                "Belirsiz kuralları open_questions alanına yaz."
                ),

            response_mime_type="application/json",
            response_json_schema=WorkflowDraft.model_json_schema(),
        ),
    )

    if not response.text:
        raise SystemExit("Gemini bir süreç taslağı döndürmedi.")

    draft = WorkflowDraft.model_validate_json(response.text)
    if draft is None:
        raise SystemExit("API yapılandırılmış bir süreç taslağı döndürmedi.")

    Path("workflow.json").write_text(
        draft.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    bpmn_dir = Path(__file__).resolve().parent / "BPMN"
    bpmn_dir.mkdir(exist_ok=True)
    bpmn_path = bpmn_dir / f"{flow_dir.absolute().name}.bpmn"
    export_bpmn(draft, bpmn_path)
    print(f"BPMN çıktısı: {bpmn_path}")


if __name__ == "__main__":
    main()