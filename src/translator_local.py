import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from IndicTransToolkit import IndicProcessor # Official toolkit

class LocalTranslator:
    def __init__(self):
        self.model_name = "ai4bharat/indictrans2-indic-en-dist-200M"
        print("⏳ Loading IndicTrans2 model and Processor...")
        
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, trust_remote_code=True)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name, trust_remote_code=True)
        
        # Initialize the official processor
        self.ip = IndicProcessor(inference=True)
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model.to(self.device)
        self.model.eval()
        
        self.src_lang = "mar_Deva" 
        self.tgt_lang = "eng_Latn"
        print(f"✅ Model & Processor ready on {self.device}")

    def translate_batch(self, text_list):
        # 1. Official Pre-processing (This fixes the AssertionError)
        # It adds the internal tags that the model expects
        batch = self.ip.preprocess_batch(
            text_list, 
            src_lang=self.src_lang, 
            tgt_lang=self.tgt_lang
        )
        
        # 2. Tokenization (Notice we don't need to pass src_lang here anymore)
        inputs = self.tokenizer(
            batch, 
            padding="longest", 
            truncation=True, 
            return_tensors="pt"
        ).to(self.device)
        
        # 3. Generation
        with torch.no_grad():
            generated_tokens = self.model.generate(
                **inputs, 
                num_beams=5, 
                max_length=256,
                use_cache=False, # Keeps it stable
            )
        
        # 4. Decoding & Official Post-processing
        translations = self.tokenizer.batch_decode(generated_tokens, skip_special_tokens=True)
        final_outputs = self.ip.postprocess_batch(translations, lang=self.tgt_lang)
        
        return final_outputs