import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

class LocalTranslator:
    def __init__(self):
        self.model_name = "ai4bharat/indictrans2-indic-en-dist-200M"
        print("⏳ Loading IndicTrans2 model...")
        
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, trust_remote_code=True)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name, trust_remote_code=True)
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model.to(self.device)
        
        self.src_lang = "mar_Deva" 
        self.tgt_lang = "eng_Latn"
        
        # CRITICAL: Set these attributes on the tokenizer object
        self.tokenizer.src_lang = self.src_lang
        self.tokenizer.tgt_lang = self.tgt_lang
        
        print(f"✅ Model loaded on {self.device}")

    def translate_batch(self, text_list):
        """Translates Marathi list to English locally."""
        
        if isinstance(text_list, str):
            text_list = [text_list]
        
        # Now tokenization should work because src_lang and tgt_lang are set
        inputs = self.tokenizer(
            text_list,
            padding=True,
            truncation=True,
            return_tensors="pt",
            max_length=256
        ).to(self.device)
        
        with torch.no_grad():
            generated_tokens = self.model.generate(
                **inputs,
                forced_bos_token_id=self.tokenizer.lang_code_to_id[self.tgt_lang],
                num_beams=5,
                max_length=256
            )
        
        translations = self.tokenizer.batch_decode(generated_tokens, skip_special_tokens=True)
        return translations