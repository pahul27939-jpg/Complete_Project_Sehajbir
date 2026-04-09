import torch
from torch.utils.data import Dataset
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Union
from transformers import AutoTokenizer

class PhishingMultiModalDataset(Dataset):
    """
    A PyTorch Dataset that loads multi-modal data for phishing detection.
    It expects a DataFrame with the following columns (at minimum):
      - 'url': The URL string.
      - 'js_trace': A string sequence or space-separated tokens representing Javascript execution traces/AST.
      - 'label': Integer label (e.g., 0 for Benign, 1 for Phishing, 2 for Malware).
    """
    DEFAULT_OPENPHISH_FILENAME = "openphish.csv"

    def __init__(
        self,
        df: pd.DataFrame,
        llm_model_name: str = "distilbert-base-uncased",
        max_url_len: int = 200,
        max_js_len: int = 500,
        char_vocab_size: int = 128,
        openphish_csv_path: Optional[Union[str, Path]] = None,
    ):
        self.df = self._prepare_training_frame(df, openphish_csv_path)
        
        # Tokenizer for the LLM channel (URL tokenization)
        self.tokenizer = AutoTokenizer.from_pretrained(llm_model_name)
        
        self.max_url_len = max_url_len
        self.max_js_len = max_js_len
        self.char_vocab_size = char_vocab_size

    @classmethod
    def _normalize_dataframe(cls, df: pd.DataFrame) -> pd.DataFrame:
        if not isinstance(df, pd.DataFrame):
            raise TypeError("df must be a pandas DataFrame")
        if "url" not in df.columns:
            raise ValueError("Dataset DataFrame must contain a 'url' column")
        if "label" not in df.columns:
            raise ValueError("Dataset DataFrame must contain a 'label' column")

        normalized = df.copy()
        normalized["url"] = normalized["url"].fillna("").astype(str).str.strip()
        normalized = normalized[normalized["url"] != ""].copy()

        if "js_trace" not in normalized.columns:
            normalized["js_trace"] = ""
        else:
            normalized["js_trace"] = normalized["js_trace"].fillna("").astype(str)

        normalized["label"] = normalized["label"].astype(int)
        return normalized[["url", "js_trace", "label"]].reset_index(drop=True)

    @classmethod
    def _resolve_openphish_path(cls, openphish_csv_path: Optional[Union[str, Path]] = None) -> Optional[Path]:
        if openphish_csv_path is not None:
            candidate = Path(openphish_csv_path)
            if candidate.is_absolute() or candidate.exists():
                return candidate

            dataset_relative_candidate = Path(__file__).resolve().parent / candidate
            if dataset_relative_candidate.exists():
                return dataset_relative_candidate

            return candidate

        default_path = Path(__file__).resolve().parent / cls.DEFAULT_OPENPHISH_FILENAME
        if default_path.exists():
            return default_path
        return None

    @classmethod
    def load_openphish_csv(cls, csv_path: Union[str, Path]) -> pd.DataFrame:
        """
        Load OpenPhish CSV data and reshape it to the multi-modal schema used by training.
        All OpenPhish rows are mapped to phishing label 1 and get an empty js_trace placeholder.
        """
        resolved_path = Path(csv_path)
        if not resolved_path.exists():
            raise FileNotFoundError(f"OpenPhish CSV not found at {resolved_path}")

        openphish_df = pd.read_csv(resolved_path)
        if "url" not in openphish_df.columns:
            raise ValueError("OpenPhish CSV must contain a 'url' column")

        normalized = openphish_df.copy()
        normalized["url"] = normalized["url"].fillna("").astype(str).str.strip()
        normalized = normalized[normalized["url"] != ""].copy()
        normalized["label"] = 1
        normalized["js_trace"] = ""

        return normalized[["url", "js_trace", "label"]].reset_index(drop=True)

    @classmethod
    def _prepare_training_frame(
        cls,
        df: pd.DataFrame,
        openphish_csv_path: Optional[Union[str, Path]] = None,
    ) -> pd.DataFrame:
        base_df = cls._normalize_dataframe(df)
        resolved_openphish_path = cls._resolve_openphish_path(openphish_csv_path)

        if resolved_openphish_path is None:
            return base_df

        openphish_df = cls.load_openphish_csv(resolved_openphish_path)
        return pd.concat([base_df, openphish_df], ignore_index=True)

    def __len__(self):
        return len(self.df)

    def _get_char_encoding(self, text, max_len):
        """
        Encodes a string into character indices for the CNN channel.
        Uses ASCII values up to char_vocab_size.
        """
        encoded = np.zeros(max_len, dtype=np.int64)
        for i, char in enumerate(text[:max_len]):
            val = ord(char)
            encoded[i] = val if val < self.char_vocab_size else 0 # 0 for unknown/out-of-vocab characters
        return torch.tensor(encoded, dtype=torch.long)

    def _simulate_evasion(self, url: str) -> str:
        """
        Simulates adversarial evasion tactics.
        Each tactic is applied independently with 10% probability, so multiple
        transformations can affect the same URL in one pass.
        """
        from urllib.parse import quote, urlparse, urlunparse

        def replace_hostname(current_url: str, new_hostname: str) -> str:
            parsed = urlparse(current_url)
            if not parsed.netloc or not parsed.hostname:
                return current_url

            netloc = parsed.netloc
            userinfo = ""
            hostport = netloc
            if "@" in netloc:
                userinfo, hostport = netloc.rsplit("@", 1)
                userinfo += "@"

            if hostport.startswith("["):
                return current_url

            port = ""
            if ":" in hostport and hostport.count(":") == 1:
                hostname_only, port_value = hostport.rsplit(":", 1)
                if port_value.isdigit():
                    port = ":" + port_value
                else:
                    hostname_only = hostport
            else:
                hostname_only = hostport

            rebuilt_netloc = f"{userinfo}{new_hostname}{port}"
            return urlunparse(parsed._replace(netloc=rebuilt_netloc))

        working_url = url

        # 10%: percent-encoding noise
        if np.random.rand() < 0.1:
            if len(working_url) > 10:
                idx = np.random.randint(5, len(working_url) - 1)
                working_url = working_url[:idx] + "%20" + working_url[idx:]

        # 10%: subdomain flooding
        if np.random.rand() < 0.1:
            parsed = urlparse(working_url)
            hostname = parsed.hostname
            if hostname:
                flooded_hostname = f"secure.login.{hostname}"
                working_url = replace_hostname(working_url, flooded_hostname)

        # 10%: homoglyph substitution in the hostname
        if np.random.rand() < 0.1:
            parsed = urlparse(working_url)
            hostname = parsed.hostname or ""
            homoglyph_map = {
                "a": "а",
                "c": "с",
                "e": "е",
                "i": "і",
                "j": "ј",
                "o": "о",
                "p": "р",
                "s": "ѕ",
                "x": "х",
                "y": "у",
                "h": "һ",
                "k": "к",
                "m": "м",
                "t": "т",
            }
            candidate_indices = [
                idx for idx, char in enumerate(hostname)
                if char.lower() in homoglyph_map
            ]
            if candidate_indices:
                replace_count = min(len(candidate_indices), int(np.random.randint(1, 3)))
                chosen_indices = np.random.choice(candidate_indices, size=replace_count, replace=False)
                hostname_chars = list(hostname)
                for idx in np.atleast_1d(chosen_indices):
                    original_char = hostname_chars[int(idx)]
                    replacement = homoglyph_map[original_char.lower()]
                    hostname_chars[int(idx)] = replacement
                working_url = replace_hostname(working_url, "".join(hostname_chars))

        # 10%: fake URL shortener wrapping
        if np.random.rand() < 0.1:
            token_chars = np.array(list("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"))
            short_code = "".join(np.random.choice(token_chars, size=5))
            working_url = f"http://bit.ly/{short_code}?url={quote(working_url, safe='')}"

        return working_url

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        
        raw_url = str(row['url'])
        # Apply data augmentation (adversarial training)
        augmented_url = self._simulate_evasion(raw_url)
        
        # 1. LLM Channel Input (Tokenized URL)
        encoded_url_llm = self.tokenizer(
            augmented_url,
            padding="max_length",
            truncation=True,
            max_length=self.max_url_len,
            return_tensors="pt"
        )
        
        # 2. CNN Channel Input (Character-level URL)
        encoded_url_char = self._get_char_encoding(augmented_url, self.max_url_len)
        
        # 3. JS sequential Trace input (Placeholder logic - would depend on actual feature extraction)
        raw_js = str(row.get('js_trace', ''))
        # For simplicity, we just character-encode the JS trace sequence for an LSTM/Transformer block
        encoded_js = self._get_char_encoding(raw_js, self.max_js_len)
        
        # Label
        label = torch.tensor(row['label'], dtype=torch.long)

        return {
            "llm_input_ids": encoded_url_llm["input_ids"].squeeze(0),
            "llm_attention_mask": encoded_url_llm["attention_mask"].squeeze(0),
            "char_seq": encoded_url_char,
            "js_seq": encoded_js,
            "label": label
        }

if __name__ == "__main__":
    # Quick test
    sample_data = pd.DataFrame({
        'url': ['http://example.com/login', 'http://malicious-site.net/verify'],
        'js_trace': ['var a=1; console.log(a);', 'eval(atob("c29tZW1hbGljaW91c2NvZGU="));'],
        'label': [0, 1]
    })
    
    dataset = PhishingMultiModalDataset(sample_data)
    sample = dataset[0]
    print("Sample keys:", sample.keys())
    print("LLM input shape:", sample['llm_input_ids'].shape)
    print("Char seq shape:", sample['char_seq'].shape)
    print("JS seq shape:", sample['js_seq'].shape)
    print("Label:", sample['label'])
