"""Pinned, local Transformers inference; no service credentials needed."""
import platform


class HFBackend:
    def __init__(self, model, threads=4):
        import torch
        import transformers
        from transformers import AutoModelForCausalLM, AutoModelForImageTextToText
        from transformers import AutoProcessor, AutoTokenizer
        self.torch = torch
        torch.set_num_threads(threads)
        torch.manual_seed(0)
        self.vision = model['capability'] == 'vision'
        kw = dict(revision=model['revision'], trust_remote_code=False)
        loader = AutoModelForImageTextToText if self.vision else AutoModelForCausalLM
        self.engine = loader.from_pretrained(
            model['model_id'], **kw, dtype=torch.float32, attn_implementation='eager'
        ).eval()
        self.processor = (AutoProcessor if self.vision else AutoTokenizer).from_pretrained(
            model['model_id'], **kw
        )
        self.runtime = dict(torch=torch.__version__, transformers=transformers.__version__,
                            python=platform.python_version(), device='cpu', dtype='float32',
                            machine=platform.machine())

    def answer(self, messages, image, max_tokens):
        kwargs = dict(add_generation_prompt=True, tokenize=True, return_dict=True,
                      return_tensors='pt')
        if self.vision:
            from PIL import Image

            rendered = []
            for i, turn in enumerate(messages):
                content = [{'type': 'text', 'text': turn['content']}]
                if image is not None and i == len(messages) - 1:
                    with Image.open(image) as source:
                        content.insert(0, {'type': 'image', 'image': source.convert('RGB')})
                rendered.append({'role': turn['role'], 'content': content})
            inputs = self.processor.apply_chat_template(rendered, **kwargs)
            decoder = self.processor.tokenizer
        else:
            inputs = self.processor.apply_chat_template(messages, **kwargs)
            decoder = self.processor
        with self.torch.inference_mode():
            tokens = self.engine.generate(**inputs, max_new_tokens=max_tokens, do_sample=False)
        completion = tokens[0][inputs['input_ids'].shape[-1]:]
        raw = decoder.decode(completion, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        return raw, len(completion)
