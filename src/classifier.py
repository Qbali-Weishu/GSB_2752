import os
import re
from typing import List, Dict, Optional, Tuple
from collections import Counter

from .config import DEFAULT_KEYWORD_RULES
from .scanner import DocumentScanner


class KeywordClassifier:
    def __init__(self, keyword_rules: Dict[str, List[str]] = None):
        self.keyword_rules = keyword_rules if keyword_rules else DEFAULT_KEYWORD_RULES
        self._build_keyword_index()

    def _build_keyword_index(self):
        self.keyword_to_category = {}
        for category, keywords in self.keyword_rules.items():
            for keyword in keywords:
                if keyword:
                    lower_keyword = keyword.lower()
                    if lower_keyword not in self.keyword_to_category:
                        self.keyword_to_category[lower_keyword] = []
                    self.keyword_to_category[lower_keyword].append(category)

    def classify_document(self, document: Dict) -> Tuple[str, List[str]]:
        title = document.get('title', '')
        file_path = document.get('file_path', '')
        
        content = self._read_document_content(file_path)
        full_text = f"{title} {content}"
        
        matched_keywords = self._extract_keywords(full_text)
        category_scores = self._calculate_category_scores(matched_keywords)
        
        if category_scores:
            primary_category = max(category_scores, key=category_scores.get)
            tags = [kw for kw, _ in matched_keywords.most_common(5)]
            return primary_category, tags
        else:
            return "未分类", []

    def classify_documents(self, documents: List[Dict]) -> List[Dict]:
        classified_docs = []
        for doc in documents:
            category, tags = self.classify_document(doc)
            doc_copy = doc.copy()
            doc_copy['category'] = category
            doc_copy['tags'] = tags
            classified_docs.append(doc_copy)
        return classified_docs

    def _read_document_content(self, file_path: str) -> str:
        if not file_path:
            return ""
        
        scanner = DocumentScanner(os.path.dirname(file_path))
        return scanner._read_file_content(file_path)

    def _extract_keywords(self, text: str) -> Counter:
        text_lower = text.lower()
        matched_keywords = Counter()
        
        for keyword, categories in self.keyword_to_category.items():
            if keyword in text_lower:
                count = text_lower.count(keyword)
                for category in categories:
                    matched_keywords[keyword] += count
        
        return matched_keywords

    def _calculate_category_scores(self, matched_keywords: Counter) -> Dict[str, int]:
        category_scores = {}
        
        for keyword, count in matched_keywords.items():
            categories = self.keyword_to_category.get(keyword.lower(), [])
            for category in categories:
                if category not in category_scores:
                    category_scores[category] = 0
                category_scores[category] += count
        
        return category_scores

    def get_categories(self) -> List[str]:
        return list(self.keyword_rules.keys())

    def get_keywords_for_category(self, category: str) -> List[str]:
        return self.keyword_rules.get(category, [])

    def add_category(self, category: str, keywords: List[str]):
        if category not in self.keyword_rules:
            self.keyword_rules[category] = []
        self.keyword_rules[category].extend(keywords)
        self._build_keyword_index()

    def remove_category(self, category: str):
        if category in self.keyword_rules:
            del self.keyword_rules[category]
            self._build_keyword_index()

    def update_category_keywords(self, category: str, keywords: List[str]):
        self.keyword_rules[category] = keywords
        self._build_keyword_index()
