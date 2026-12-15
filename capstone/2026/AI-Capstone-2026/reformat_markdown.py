import sys
import re

def reformat(file_path):
    with open(file_path, "r") as f:
        content = f.read()
        
    # Extract the 'Full Responses' section
    full_responses_idx = content.find("## Full Responses")
    if full_responses_idx == -1:
        print("Could not find Full Responses")
        return
        
    full_responses = content[full_responses_idx:]
    
    # We will build a new document
    new_doc = []
    new_doc.append("# Gemma 4 Models: Full Inference Comparison")
    new_doc.append("")
    new_doc.append("This document compares the raw pre-trained Base models against the Supervised Fine-Tuned (SFT) versions.")
    new_doc.append("- **Base models:** Greedy/sampling raw continuation without chat templates.")
    new_doc.append("- **SFT models:** Uses the chat template from training.")
    new_doc.append("- **Decoding:** temperature=0.8, top_k=50, max_new_tokens=128.")
    new_doc.append("")
    
    # We will create a much cleaner layout without the giant unreadable table.
    
    # Split by prompts
    prompts_data = full_responses.split("### Prompt: `")
    
    for pd in prompts_data[1:]:
        prompt_end = pd.find("`")
        prompt = pd[:prompt_end]
        
        new_doc.append(f"## Prompt: `{prompt}`")
        new_doc.append("")
        
        # Extract models
        models = [
            ("Gemma4-2B Base", r'\*\*Gemma4-2B Base:\*\*\n```(.*?)```'),
            ("Gemma4-2B SFT", r'\*\*Gemma4-2B SFT:\*\*\n```(.*?)```'),
            ("Gemma4-4B Base", r'\*\*Gemma4-4B Base:\*\*\n```(.*?)```'),
            ("Gemma4-4B SFT", r'\*\*Gemma4-4B SFT:\*\*\n```(.*?)```')
        ]
        
        for model_name, regex in models:
            m = re.search(regex, pd, re.DOTALL)
            if m:
                response = m.group(1).strip()
                new_doc.append(f"### {model_name}")
                # Use blockquotes for readability instead of code blocks which don't wrap nicely sometimes
                # Actually, code blocks are fine if they wrap, but markdown blockquotes look cleaner for text.
                if response:
                    for line in response.split('\n'):
                        new_doc.append(f"> {line}")
                else:
                    new_doc.append("> *(No response)*")
                new_doc.append("")
                
        new_doc.append("---")
        new_doc.append("")

    with open(file_path, "w") as f:
        f.write("\n".join(new_doc))

reformat("Part Gemma/full_model_comparison.md")
reformat("Part Gemma/sft_model_comparison.md") # Also fix the sft one
