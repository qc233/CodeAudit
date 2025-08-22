import torch
import ollama
from flask import Response, stream_with_context
from openai import OpenAI
from transformers import AutoModelForCausalLM, AutoTokenizer

from config import Config


class Audit:
    def __init__(self, model_path, device='cuda', max_memory='4GB'):
        self.tokenizer = None
        self.model = None
        self.model_path = model_path
        self.device = device
        self.max_memory = max_memory
        self.loaded = False

    def load(self):
        if self.loaded:
            return
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_path,
            torch_dtype="auto",
            device_map=self.device,
            max_memory=self.max_memory
        )
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)

    def delete(self):
        if not self.loaded:
            return
        del self.model
        del self.tokenizer
        torch.cuda.empty_cache()
        self.loaded = False

    def chat_once(self, system, prompt):
        if not self.loaded:
            self.load()
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt}
        ]
        text = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        model_inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)

        generated_ids = self.model.generate(
            **model_inputs,
            max_new_tokens=512
        )
        generated_ids = [
            output_ids[len(input_ids):] for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
        ]

        return self.tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]

    def chat_stream(self, system, prompt):
        for response in ollama.chat(model=self.model_path, messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt}
        ], stream=True):
            yield f"{response['message']['content']}"


class OllamaAudit(Audit):
    def __init__(self, model_path, device='cuda', max_memory='4GB'):
        super().__init__(model_path, device, max_memory)
        self.model_path = model_path

    def load(self):
        ollama.pull(self.model_path)

    def delete(self):
        import os
        os.system("pkill ollama")

    def chat_once(self, system, prompt):
        response = ollama.chat(model=self.model_path, messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt}
        ])
        return response["message"]["content"]

    def chat_stream(self, system, prompt):
        for response in ollama.chat(model=self.model_path, messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt}
        ], stream=True):
            yield f"{response['message']['content']}"

class OpenaiAudit(Audit):
    def __init__(self, model_name, base_url):
        super().__init__(model_name, base_url)
        self.client = None
        self.model_name = model_name
        self.base_url = base_url

        self.load()

    def load(self):
        if self.loaded:
            return
        key = 0
        if 'deepseek' in self.base_url:
            key = Config.DEEPSEEK_KEY
        elif 'openai' in self.base_url:
            key = Config.OPENAI_KEY
        if key == 0:
            raise RuntimeError('key 未定义')
        self.client = OpenAI(api_key=key, base_url=self.base_url)
        self.loaded = True

    def delete(self):
        del self.client

    def chat_once(self, system, prompt):
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            max_tokens=4096,
            temperature=0.7,
            stream=False
        )

        return response.choices[0].message.content

    def chat_stream(self, system, prompt):
        stream = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            stream=True
        )

        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content


