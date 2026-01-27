#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de OSINT para investigação de perfis do Instagram
Script criado para o Aulão Semanal #086 com foco em Investigação de Contas do Instagram.
Para acompanhar minhas aulas de investigação digital, haking e privacidade, acesse: https://aulao.brunofraga.com/

Autor: Bruno Fraga @brunofragax
Versão: I don't know - script rapido - criado com manus.ai em 15min - porém efetivo)
"""

import argparse
import csv
import json
import logging
import os
import shutil
import sys
import time
from datetime import datetime
from urllib.parse import quote_plus

import requests


class Colors:
    """Cores para output no terminal"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


class InstagramInvestigatorCLI:
    def __init__(self):
        self.current_data = None
        self.raw_payloads = {}
        self.current_summary = None
        self.brand_name = "Instagram OSINT"
        self.brand_tagline = "Ferramenta criada para o Aulão com Bruno Fraga"
        self.brand_handle = "@brunofragax"
        self.brand_purpose = "Para fins educacionais e investigativos."
        self.screen_width = max(72, min(96, shutil.get_terminal_size((80, 20)).columns))
        self.theme = {
            "accent": Colors.HEADER,
            "primary": Colors.OKBLUE,
            "secondary": Colors.OKCYAN,
            "success": Colors.OKGREEN,
            "warning": Colors.WARNING,
            "danger": Colors.FAIL,
        }
        self.logger = None
        self.cache_path = None
        self.cache_ttl = 3600
        self.max_posts = 2000
        self.ai_model_path = "investigator_model.json"
        self.ai_model = {
            "weights": {
                "follower_count": 0.001,
                "following_count": -0.0005,
                "media_count": 0.01,
                "is_verified": 2.0,
                "is_business": 1.0,
                "engagement_rate": 1.5,
                "public_osint_profiles": 0.5,
                "username_presence": 0.2,
            },
            "bias": 0.0,
        }
        self.setup_logger()
        self.load_ai_model()

    def setup_logger(self, log_path="instagram_investigator.log"):
        """Configura logging estruturado para auditoria local."""
        self.logger = logging.getLogger("instagram_investigator")
        if self.logger.handlers:
            return
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

    def log_event(self, message):
        """Registra eventos importantes no log."""
        if self.logger:
            self.logger.info(message)

    def sanitize_filename(self, text):
        """Garante nome de arquivo seguro."""
        if not text:
            return "instagram_report"
        allowed = "-_"
        sanitized = "".join(ch for ch in text if ch.isalnum() or ch in allowed)
        return sanitized or "instagram_report"

    def truncate_value(self, value, limit=2000):
        """Limita o tamanho de valores longos para evitar explosão no output."""
        if not isinstance(value, str):
            value = str(value)
        return value if len(value) <= limit else value[:limit] + "..."

    def ensure_output_dir(self, output_dir):
        """Cria diretório de saída, se necessário."""
        os.makedirs(output_dir, exist_ok=True)
        return output_dir

    def load_cache(self):
        """Carrega dados em cache, se disponível."""
        if not self.cache_path or not os.path.exists(self.cache_path):
            return {}
        try:
            with open(self.cache_path, "r", encoding="utf-8") as file_handle:
                return json.load(file_handle)
        except Exception:
            return {}

    def load_ai_model(self):
        """Carrega modelo simples treinável a partir de arquivo."""
        if not self.ai_model_path or not os.path.exists(self.ai_model_path):
            return
        try:
            with open(self.ai_model_path, "r", encoding="utf-8") as file_handle:
                data = json.load(file_handle)
                if isinstance(data, dict):
                    self.ai_model.update(data)
        except Exception:
            self.show_warning("Não foi possível carregar o modelo de IA.")

    def save_ai_model(self):
        """Salva o modelo simples treinável em arquivo."""
        if not self.ai_model_path:
            return
        try:
            with open(self.ai_model_path, "w", encoding="utf-8") as file_handle:
                json.dump(self.ai_model, file_handle, ensure_ascii=False, indent=2)
        except Exception:
            self.show_warning("Não foi possível salvar o modelo de IA.")

    def extract_ai_features(self, data):
        """Extrai features numéricas para o modelo treinável."""
        engagement = self.current_summary.get("engagement", {}) if self.current_summary else {}
        return {
            "follower_count": float(data.get("follower_count") or 0),
            "following_count": float(data.get("following_count") or 0),
            "media_count": float(data.get("media_count") or 0),
            "is_verified": 1.0 if data.get("is_verified") else 0.0,
            "is_business": 1.0 if data.get("is_business") else 0.0,
            "engagement_rate": float(engagement.get("engagement_rate") or 0),
            "public_osint_profiles": float(len(data.get("public_osint_profiles") or [])),
            "username_presence": float(len(data.get("username_presence") or [])),
        }

    def ai_predict_score(self, data):
        """Calcula pontuação do modelo treinável."""
        features = self.extract_ai_features(data)
        weights = self.ai_model.get("weights", {})
        score = self.ai_model.get("bias", 0.0)
        for key, value in features.items():
            score += weights.get(key, 0.0) * value
        return round(score, 4), features

    def ai_train(self, data, label, learning_rate=0.01):
        """Treina o modelo com rótulo supervisionado simples."""
        score, features = self.ai_predict_score(data)
        error = label - score
        weights = self.ai_model.get("weights", {})
        for key, value in features.items():
            weights[key] = weights.get(key, 0.0) + learning_rate * error * value
        self.ai_model["weights"] = weights
        self.ai_model["bias"] = self.ai_model.get("bias", 0.0) + learning_rate * error
        self.save_ai_model()
        return {"score_before": score, "error": error, "label": label}

    def ai_train_from_csv(self, csv_path, learning_rate=0.01, min_rows=100000, max_rows=5000000):
        """Treina o modelo a partir de CSV com campos esperados."""
        if not os.path.exists(csv_path):
            return {"error": "Arquivo CSV não encontrado"}
        updated = 0
        try:
            with open(csv_path, "r", encoding="utf-8") as file_handle:
                reader = csv.DictReader(file_handle)
                for row in reader:
                    updated += 1
                    if updated == min_rows + 1:
                        break
                if updated < min_rows:
                    return {
                        "error": (
                            f"CSV possui {updated} linhas. É necessário no mínimo {min_rows} "
                            "para treinar o modelo com segurança."
                        )
                    }

                file_handle.seek(0)
                reader = csv.DictReader(file_handle)
                updated = 0
                for row in reader:
                    if updated >= max_rows:
                        break
                    sample = {
                        "follower_count": float(row.get("follower_count") or 0),
                        "following_count": float(row.get("following_count") or 0),
                        "media_count": float(row.get("media_count") or 0),
                        "is_verified": (row.get("is_verified") or "").lower() in {"1", "true", "yes", "sim"},
                        "is_business": (row.get("is_business") or "").lower() in {"1", "true", "yes", "sim"},
                        "public_osint_profiles": [None] * int(row.get("public_osint_profiles") or 0),
                        "username_presence": [None] * int(row.get("username_presence") or 0),
                    }
                    engagement_rate = float(row.get("engagement_rate") or 0)
                    self.current_summary = {"engagement": {"engagement_rate": engagement_rate}}
                    label = float(row.get("label") or 0)
                    self.ai_train(sample, label, learning_rate=learning_rate)
                    updated += 1
                return {"updated": updated}
        except Exception as exc:
            return {"error": str(exc)}

    def save_cache(self, cache_data):
        """Salva cache no disco."""
        if not self.cache_path:
            return
        try:
            with open(self.cache_path, "w", encoding="utf-8") as file_handle:
                json.dump(cache_data, file_handle, ensure_ascii=False, indent=2)
        except Exception:
            self.show_warning("Não foi possível salvar o cache local.")

    def print_banner(self):
        """Exibe banner da aplicação"""
        logo = [
            "██╗███╗   ██╗███████╗████████╗ █████╗ ",
            "██║████╗  ██║██╔════╝╚══██╔══╝██╔══██╗",
            "██║██╔██╗ ██║███████╗   ██║   ███████║",
            "██║██║╚██╗██║╚════██║   ██║   ██╔══██║",
            "██║██║ ╚████║███████║   ██║   ██║  ██║",
            "╚═╝╚═╝  ╚═══╝╚══════╝   ╚═╝   ╚═╝  ╚═╝",
        ]
        self.print_panel(logo, color=self.theme["accent"], icon="✨", title="Instagram OSINT")
        self.print_panel(
            [
                f"{self.brand_tagline}",
                f"{self.brand_purpose}",
                f"{self.brand_handle}",
            ],
            color=self.theme["secondary"],
            icon="🔎",
            title="Investigação Digital",
        )

    def print_panel(self, lines, color=Colors.OKCYAN, icon="✨", title=None):
        """Renderiza um painel estilizado no terminal."""
        content_width = self.screen_width - 4
        top = f"╔{'═' * (self.screen_width - 2)}╗"
        bottom = f"╚{'═' * (self.screen_width - 2)}╝"
        print(f"{color}{Colors.BOLD}{top}{Colors.ENDC}")
        if title:
            title_line = f"{icon} {title} {icon}"
            padded = title_line.center(content_width)
            print(f"{color}{Colors.BOLD}║ {padded} ║{Colors.ENDC}")
            print(f"{color}{Colors.BOLD}╟{'─' * (self.screen_width - 2)}╢{Colors.ENDC}")
        for line in lines:
            padded = line.center(content_width)
            print(f"{color}{Colors.BOLD}║ {padded} ║{Colors.ENDC}")
        print(f"{color}{Colors.BOLD}{bottom}{Colors.ENDC}")

    def print_section_title(self, title, icon="📌"):
        """Exibe um título de seção estilizado."""
        heading = f"{icon} {title}"
        print(f"\n{self.theme['primary']}{Colors.BOLD}{heading}{Colors.ENDC}")
        print(f"{self.theme['primary']}{'━' * len(heading)}{Colors.ENDC}")

    def format_kv_line(self, label, value, color=Colors.OKCYAN):
        """Formata uma linha chave-valor com alinhamento consistente."""
        label_str = f"{label}:".ljust(26)
        return f"   {Colors.BOLD}{label_str}{Colors.ENDC}{color}{value}{Colors.ENDC}"

    def print_menu(self, items, title="MENU PRINCIPAL"):
        """Imprime um menu estilizado."""
        lines = [f"[{idx}] {label}" for idx, label in items]
        self.print_panel(lines, color=self.theme["primary"], icon="🧭", title=title)

    def print_tutorial(self):
        """Exibe tutorial para obter session ID"""
        self.print_section_title("Como obter o Session ID do Instagram", icon="📋")
        steps = [
            "Abra o Instagram no navegador e faça login",
            "Pressione F12 para abrir as ferramentas de desenvolvedor",
            "Vá na aba “Application” ou “Aplicação”",
            "No menu lateral, clique em Cookies → https://www.instagram.com",
            "Procure por “sessionid” e copie o valor",
        ]
        for idx, step in enumerate(steps, start=1):
            print(f"{self.theme['primary']}{idx}.{Colors.ENDC} {step}")
        print(
            f"\n{self.theme['warning']}⚠️  IMPORTANTE: Mantenha seu session ID seguro e não compartilhe!{Colors.ENDC}"
        )

    def get_user_input(self):
        """Coleta dados do usuário via input interativo"""
        self.print_panel(
            ["Informe os dados abaixo para iniciar a investigação."],
            color=self.theme["secondary"],
            icon="🧾",
            title="Dados para Investigação",
        )

        username = self.prompt_for_username()
        session_id = self.prompt_for_session_id()

        return username, session_id

    def prompt_for_username(self):
        """Solicita e valida o username do Instagram."""
        while True:
            username = input(f"{Colors.OKGREEN}👤 Username do Instagram (sem @): {Colors.ENDC}").strip()
            if username:
                if username.startswith('@'):
                    username = username[1:]
                    print(f"{Colors.WARNING}   @ removido automaticamente{Colors.ENDC}")

                if self.is_valid_username(username):
                    return username
                print(
                    f"{Colors.FAIL}❌ Username inválido! Use apenas letras, números, pontos e underscores.{Colors.ENDC}"
                )
            else:
                print(f"{Colors.FAIL}❌ Username é obrigatório!{Colors.ENDC}")

    def prompt_for_session_id(self):
        """Solicita o session ID do Instagram."""
        while True:
            session_id = input(f"{Colors.OKGREEN}🔑 Session ID do Instagram: {Colors.ENDC}").strip()
            if session_id:
                return session_id
            print(f"{Colors.FAIL}❌ Session ID é obrigatório!{Colors.ENDC}")

    def is_valid_username(self, username):
        """Valida se o username possui caracteres válidos."""
        return username.replace('_', '').replace('.', '').isalnum()

    def show_progress(self, message):
        """Mostra progresso da operação"""
        print(f"{self.theme['secondary']}⏳ {message}...{Colors.ENDC}")

    def show_success(self, message):
        """Mostra mensagem de sucesso"""
        print(f"{self.theme['success']}✅ {message}{Colors.ENDC}")

    def show_error(self, message):
        """Mostra mensagem de erro"""
        print(f"{self.theme['danger']}❌ {message}{Colors.ENDC}")

    def show_warning(self, message):
        """Mostra mensagem de aviso"""
        print(f"{self.theme['warning']}⚠️  {message}{Colors.ENDC}")

    def request_with_retry(self, method, url, headers=None, cookies=None, data=None, timeout=30, retries=2):
        """Faz requisições HTTP com retry e backoff simples."""
        attempt = 0
        last_error = None
        while attempt <= retries:
            try:
                response = requests.request(
                    method,
                    url,
                    headers=headers,
                    cookies=cookies,
                    data=data,
                    timeout=timeout,
                )
                return response
            except requests.exceptions.RequestException as exc:
                last_error = exc
                wait_time = 1 + attempt
                self.show_warning(f"Erro de rede, tentando novamente em {wait_time}s")
                time.sleep(wait_time)
                attempt += 1

        raise requests.exceptions.RequestException(str(last_error))

    def fetch_json(self, url, headers=None, timeout=20):
        """Busca JSON em endpoints públicos com fallback seguro."""
        try:
            response = self.request_with_retry("get", url, headers=headers, timeout=timeout)
            if response.status_code in {200, 201}:
                return response.json()
            return {"_error": f"HTTP {response.status_code}"}
        except (requests.exceptions.RequestException, json.JSONDecodeError) as exc:
            return {"_error": str(exc)}

    def sanitize_text(self, text):
        """Remove caracteres que podem quebrar relatórios ou exports."""
        if not isinstance(text, str):
            return ""
        return " ".join(text.replace("\n", " ").replace("\r", " ").split())

    def mask_secret(self, secret, visible=4):
        """Oculta parte de um segredo exibido em logs."""
        if not secret or len(secret) <= visible:
            return "*" * len(secret)
        return f"{secret[:visible]}{'*' * (len(secret) - visible)}"

    def extract_hashtags(self, posts):
        """Extrai hashtags mais comuns das legendas."""
        if not posts:
            return []

        counts = {}
        for post in posts:
            caption = self.sanitize_text(post.get("caption") or "")
            for word in caption.split():
                if word.startswith("#") and len(word) > 1:
                    tag = word.lower().strip("#.,!?:;()[]{}\"")
                    if tag:
                        counts[tag] = counts.get(tag, 0) + 1

        sorted_tags = sorted(counts.items(), key=lambda item: item[1], reverse=True)
        return sorted_tags[:10]

    def extract_mentions(self, posts):
        """Extrai menções mais comuns das legendas."""
        if not posts:
            return []

        counts = {}
        for post in posts:
            caption = self.sanitize_text(post.get("caption") or "")
            for word in caption.split():
                if word.startswith("@") and len(word) > 1:
                    handle = word.lower().strip("@.,!?:;()[]{}\"")
                    if handle:
                        counts[handle] = counts.get(handle, 0) + 1

        sorted_handles = sorted(counts.items(), key=lambda item: item[1], reverse=True)
        return sorted_handles[:10]

    def summarize_posts(self, posts, follower_count):
        """Gera métricas derivadas com base nos posts recentes."""
        if not posts:
            return {}

        like_counts = [post.get("like_count", 0) or 0 for post in posts]
        comment_counts = [post.get("comment_count", 0) or 0 for post in posts]
        avg_likes = sum(like_counts) / len(like_counts) if like_counts else 0
        avg_comments = sum(comment_counts) / len(comment_counts) if comment_counts else 0
        engagement_rate = 0
        if follower_count and follower_count > 0:
            engagement_rate = ((avg_likes + avg_comments) / follower_count) * 100

        return {
            "posts_analyzed": len(posts),
            "avg_likes": round(avg_likes, 2),
            "avg_comments": round(avg_comments, 2),
            "engagement_rate": round(engagement_rate, 4),
        }

    def build_public_links(self, data):
        """Gera links úteis com base no perfil."""
        username = data.get("username") or ""
        links = {
            "instagram_profile": f"https://www.instagram.com/{username}/" if username else None,
            "external_url": data.get("external_url"),
        }
        return {key: value for key, value in links.items() if value}

    def build_osint_links(self, data):
        """Monta links de OSINT úteis com base nos dados coletados."""
        username = data.get("username") or ""
        full_name = data.get("full_name") or ""
        public_email = data.get("public_email") or ""
        public_phone = data.get("public_phone_number") or ""
        search_queries = {
            "google_username": f"https://www.google.com/search?q={quote_plus(username)}" if username else None,
            "google_full_name": f"https://www.google.com/search?q={quote_plus(full_name)}" if full_name else None,
            "duckduckgo_username": f"https://duckduckgo.com/?q={quote_plus(username)}" if username else None,
            "bing_username": f"https://www.bing.com/search?q={quote_plus(username)}" if username else None,
            "yandex_username": f"https://yandex.com/search/?text={quote_plus(username)}" if username else None,
            "instagram_site_search": (
                f"https://www.google.com/search?q={quote_plus(f'site:instagram.com {username}')}"
                if username
                else None
            ),
            "email_search": (
                f"https://www.google.com/search?q={quote_plus(public_email)}" if public_email else None
            ),
            "phone_search": (
                f"https://www.google.com/search?q={quote_plus(public_phone)}" if public_phone else None
            ),
        }

        tools = {
            "social_searcher": "https://www.social-searcher.com/",
            "whatsmyname": "https://whatsmyname.app/",
            "namecheckup": "https://namecheckup.com/",
            "instant_username_search": "https://instantusername.com/",
        }

        resources = {key: value for key, value in search_queries.items() if value}
        resources.update(tools)
        return resources

    def build_advanced_search_links(self, data):
        """Gera consultas avançadas para dados pessoais identificáveis."""
        full_name = data.get("full_name") or ""
        public_email = data.get("public_email") or ""
        public_phone = data.get("public_phone_number") or ""
        username = data.get("username") or ""

        queries = {}
        if full_name:
            queries["google_nome_exato"] = f"https://www.google.com/search?q={quote_plus(f'\"{full_name}\"')}"
            queries["google_nome_instagram"] = (
                f"https://www.google.com/search?q={quote_plus(f'\"{full_name}\" instagram')}"
            )
            queries["google_nome_linkedin"] = (
                f"https://www.google.com/search?q={quote_plus(f'\"{full_name}\" site:linkedin.com')}"
            )
        if public_email:
            queries["google_email_exato"] = f"https://www.google.com/search?q={quote_plus(f'\"{public_email}\"')}"
            queries["google_email_site"] = (
                f"https://www.google.com/search?q={quote_plus(f'\"{public_email}\" site:pastebin.com')}"
            )
        if public_phone:
            queries["google_telefone_exato"] = (
                f"https://www.google.com/search?q={quote_plus(f'\"{public_phone}\"')}"
            )
        if username:
            queries["google_username_exato"] = (
                f"https://www.google.com/search?q={quote_plus(f'\"{username}\"')}"
            )

        return queries

    def build_contact_lookup_links(self, data):
        """Gera links para bases públicas confiáveis de pesquisa por contato."""
        full_name = data.get("full_name") or ""
        public_email = data.get("public_email") or ""
        public_phone = data.get("public_phone_number") or ""
        username = data.get("username") or ""

        links = {
            "intelx_email": (
                f"https://intelx.io/?s={quote_plus(public_email)}" if public_email else None
            ),
            "intelx_phone": (
                f"https://intelx.io/?s={quote_plus(public_phone)}" if public_phone else None
            ),
            "intelx_name": (
                f"https://intelx.io/?s={quote_plus(full_name)}" if full_name else None
            ),
            "phonebook_email": (
                f"https://phonebook.cz/?q={quote_plus(public_email)}" if public_email else None
            ),
            "phonebook_name": (
                f"https://phonebook.cz/?q={quote_plus(full_name)}" if full_name else None
            ),
            "holehe": "https://github.com/megadose/holehe",
            "epieos": "https://epieos.com/",
            "emailrep": "https://emailrep.io/",
            "whatsmyname": "https://whatsmyname.app/",
            "namecheckup": "https://namecheckup.com/",
        }

        if username:
            links["namecheckup_username"] = f"https://namecheckup.com/"

        return {key: value for key, value in links.items() if value}

    def fetch_public_osint_profiles(self, username):
        """Busca perfis em bases públicas conhecidas com match exato."""
        if not username:
            return []

        results = []
        lower_username = username.lower()

        github = self.fetch_json(f"https://api.github.com/users/{username}")
        if github and not github.get("_error") and github.get("login", "").lower() == lower_username:
            results.append(
                {
                    "source": "GitHub",
                    "confidence": "alta",
                    "url": github.get("html_url"),
                    "summary": {
                        "login": github.get("login"),
                        "name": github.get("name"),
                        "bio": github.get("bio"),
                        "blog": github.get("blog"),
                        "location": github.get("location"),
                        "followers": github.get("followers"),
                        "following": github.get("following"),
                        "public_repos": github.get("public_repos"),
                        "created_at": github.get("created_at"),
                    },
                }
            )

        gitlab = self.fetch_json(f"https://gitlab.com/api/v4/users?username={quote_plus(username)}")
        if isinstance(gitlab, list):
            exact = next((user for user in gitlab if user.get("username", "").lower() == lower_username), None)
            if exact:
                results.append(
                    {
                        "source": "GitLab",
                        "confidence": "alta",
                        "url": exact.get("web_url"),
                        "summary": {
                            "username": exact.get("username"),
                            "name": exact.get("name"),
                            "state": exact.get("state"),
                            "created_at": exact.get("created_at"),
                        },
                    }
                )

        reddit_headers = {"User-Agent": "instagram-osint/1.0"}
        reddit = self.fetch_json(f"https://www.reddit.com/user/{username}/about.json", headers=reddit_headers)
        if reddit and not reddit.get("_error") and reddit.get("data", {}).get("name", "").lower() == lower_username:
            data = reddit.get("data", {})
            results.append(
                {
                    "source": "Reddit",
                    "confidence": "alta",
                    "url": f"https://www.reddit.com/user/{username}/",
                    "summary": {
                        "name": data.get("name"),
                        "total_karma": data.get("total_karma"),
                        "created_utc": data.get("created_utc"),
                        "is_employee": data.get("is_employee"),
                    },
                }
            )

        hacker_news = self.fetch_json(f"https://hacker-news.firebaseio.com/v0/user/{username}.json")
        if hacker_news and not hacker_news.get("_error") and hacker_news.get("id", "").lower() == lower_username:
            results.append(
                {
                    "source": "Hacker News",
                    "confidence": "alta",
                    "url": f"https://news.ycombinator.com/user?id={username}",
                    "summary": {
                        "id": hacker_news.get("id"),
                        "karma": hacker_news.get("karma"),
                        "created": hacker_news.get("created"),
                        "about": self.truncate_value(hacker_news.get("about", ""), 500),
                    },
                }
            )

        stackoverflow = self.fetch_json(
            "https://api.stackexchange.com/2.3/users"
            f"?inname={quote_plus(username)}&site=stackoverflow&pagesize=5"
        )
        if stackoverflow and not stackoverflow.get("_error"):
            items = stackoverflow.get("items", [])
            exact = next(
                (item for item in items if item.get("display_name", "").lower() == lower_username), None
            )
            if exact:
                results.append(
                    {
                        "source": "Stack Overflow",
                        "confidence": "alta",
                        "url": exact.get("link"),
                        "summary": {
                            "display_name": exact.get("display_name"),
                            "reputation": exact.get("reputation"),
                            "user_id": exact.get("user_id"),
                            "profile_image": exact.get("profile_image"),
                        },
                    }
                )

        keybase = self.fetch_json(
            f"https://keybase.io/_/api/1.0/user/lookup.json?usernames={quote_plus(username)}"
        )
        if keybase and not keybase.get("_error"):
            them = keybase.get("them", [])
            if them:
                user = them[0]
                results.append(
                    {
                        "source": "Keybase",
                        "confidence": "alta",
                        "url": f"https://keybase.io/{username}",
                        "summary": {
                            "username": user.get("basics", {}).get("username"),
                            "full_name": user.get("profile", {}).get("full_name"),
                            "bio": user.get("profile", {}).get("bio"),
                        },
                    }
                )

        return results

    def username_presence_check(self, username):
        """Verifica presença de username em serviços públicos."""
        if not username:
            return []
        services = [
            ("GitHub", f"https://github.com/{username}"),
            ("Twitter", f"https://twitter.com/{username}"),
            ("TikTok", f"https://www.tiktok.com/@{username}"),
            ("YouTube", f"https://www.youtube.com/@{username}"),
            ("Pinterest", f"https://www.pinterest.com/{username}"),
            ("Reddit", f"https://www.reddit.com/user/{username}"),
            ("Twitch", f"https://www.twitch.tv/{username}"),
            ("Medium", f"https://medium.com/@{username}"),
            ("Telegram", f"https://t.me/{username}"),
        ]

        results = []
        for name, url in services:
            try:
                response = self.request_with_retry("get", url, timeout=12, retries=1)
                status = response.status_code
                results.append({"service": name, "url": url, "status": status})
            except requests.exceptions.RequestException as e:
                results.append({"service": name, "url": url, "status": None, "error": str(e)})
        return results

    def check_profile_url(self, username):
        """Verifica se o perfil público responde no Instagram (sem autenticação)."""
        if not username:
            return {"status": None, "error": "Username não informado"}
        url = f"https://www.instagram.com/{username}/"
        try:
            response = self.request_with_retry("get", url, timeout=15)
            return {"status": response.status_code, "url": url, "error": None}
        except requests.exceptions.RequestException as e:
            return {"status": None, "url": url, "error": str(e)}

    def build_summary(self, data):
        """Cria um resumo com métricas derivadas e insights."""
        posts = data.get("recent_posts") or []
        follower_count = data.get("follower_count") or 0
        post_summary = self.summarize_posts(posts, follower_count)

        summary = {
            "username": data.get("username"),
            "user_id": data.get("userID"),
            "is_private": data.get("is_private"),
            "is_verified": data.get("is_verified"),
            "is_business": data.get("is_business"),
            "follower_count": follower_count,
            "following_count": data.get("following_count"),
            "media_count": data.get("media_count"),
            "engagement": post_summary,
            "top_hashtags": self.extract_hashtags(posts),
            "top_mentions": self.extract_mentions(posts),
            "public_links": self.build_public_links(data),
            "osint_links": self.build_osint_links(data),
            "public_db_profiles": data.get("public_osint_profiles", []),
            "advanced_search_links": self.build_advanced_search_links(data),
            "contact_lookup_links": self.build_contact_lookup_links(data),
            "ai_score": self.ai_predict_score(data)[0],
            "exported_at": datetime.now().isoformat(),
        }
        self.current_summary = summary
        return summary

    def build_html_report(self, data):
        """Gera relatório HTML com layout profissional."""
        summary = self.current_summary or self.build_summary(data)
        profile_url = summary.get("public_links", {}).get("instagram_profile", "")
        external_url = summary.get("public_links", {}).get("external_url", "")
        def safe(value):
            return self.sanitize_text(str(value)) if value is not None else "N/A"

        recent_posts_html = ""
        if data.get("recent_posts"):
            rows = []
            for post in data["recent_posts"]:
                post_date = (
                    datetime.fromtimestamp(post["taken_at"]).strftime('%d/%m/%Y %H:%M')
                    if post.get("taken_at")
                    else "N/A"
                )
                rows.append(
                    f"<tr><td>{safe(post_date)}</td><td>{safe(post.get('like_count', 'N/A'))}</td>"
                    f"<td>{safe(post.get('comment_count', 'N/A'))}</td>"
                    f"<td>{safe(post.get('view_count', 'N/A'))}</td></tr>"
                )
            recent_posts_html = (
                "<h3>Posts Recentes</h3>"
                "<table><thead><tr><th>Data</th><th>Likes</th><th>Comentários</th>"
                "<th>Views</th></tr></thead><tbody>"
                + "".join(rows)
                + "</tbody></table>"
            )

        osint_links = summary.get("osint_links", {})
        osint_html = ""
        if osint_links:
            items = "".join(
                [
                    f"<li><strong>{self.sanitize_text(key.replace('_', ' ').title())}</strong>: "
                    f"<a href=\"{url}\">{url}</a></li>"
                    for key, url in osint_links.items()
                ]
            )
            osint_html = f"<div class=\"card\"><h3>Recursos OSINT</h3><ul>{items}</ul></div>"

        public_db_html = ""
        public_db_profiles = summary.get("public_db_profiles", [])
        if public_db_profiles:
            entries = []
            for entry in public_db_profiles:
                summary_items = "".join(
                    [
                        f"<li><strong>{self.sanitize_text(k)}</strong>: {self.truncate_value(v, 500)}</li>"
                        for k, v in entry.get("summary", {}).items()
                    ]
                )
                entries.append(
                    "<div class=\"card\">"
                    f"<h3>{self.sanitize_text(entry.get('source', 'Fonte'))}</h3>"
                    f"<p><strong>URL:</strong> <a href=\"{entry.get('url', '#')}\">{entry.get('url', 'N/A')}</a></p>"
                    f"<p><strong>Confiança:</strong> {self.sanitize_text(entry.get('confidence', 'N/A'))}</p>"
                    f"<ul>{summary_items}</ul>"
                    "</div>"
                )
            public_db_html = "".join(entries)

        advanced_links = summary.get("advanced_search_links", {})
        advanced_html = ""
        if advanced_links:
            items = "".join(
                [
                    f"<li><strong>{self.sanitize_text(key.replace('_', ' ').title())}</strong>: "
                    f"<a href=\"{url}\">{url}</a></li>"
                    for key, url in advanced_links.items()
                ]
            )
            advanced_html = f"<div class=\"card\"><h3>Consultas Avançadas</h3><ul>{items}</ul></div>"

        contact_links = summary.get("contact_lookup_links", {})
        contact_html = ""
        if contact_links:
            items = "".join(
                [
                    f"<li><strong>{self.sanitize_text(key.replace('_', ' ').title())}</strong>: "
                    f"<a href=\"{url}\">{url}</a></li>"
                    for key, url in contact_links.items()
                ]
            )
            contact_html = f"<div class=\"card\"><h3>Bases de Contato</h3><ul>{items}</ul></div>"

        ai_html = ""
        if summary.get("ai_score") is not None:
            ai_html = (
                "<div class=\"card\"><h3>IA Treinável</h3>"
                f"<p><strong>Pontuação IA:</strong> {self.sanitize_text(summary.get('ai_score'))}</p>"
                "</div>"
            )
        hashtags = summary.get("top_hashtags", [])
        mentions = summary.get("top_mentions", [])
        hashtags_line = ", ".join([f"#{tag} ({count})" for tag, count in hashtags]) or "N/A"
        mentions_line = ", ".join([f"@{handle} ({count})" for handle, count in mentions]) or "N/A"

        html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <title>Relatório Instagram - @{safe(data.get('username', 'N/A'))}</title>
  <style>
    body {{ font-family: 'Segoe UI', sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; }}
    .container {{ max-width: 980px; margin: 0 auto; padding: 32px; }}
    .header {{ background: linear-gradient(135deg, #7c3aed, #0ea5e9); padding: 28px; border-radius: 16px; }}
    .header h1 {{ margin: 0; font-size: 28px; }}
    .header p {{ margin: 6px 0 0; }}
    .card {{ background: #111827; padding: 20px; margin-top: 20px; border-radius: 14px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }}
    .label {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.08em; }}
    .value {{ font-size: 16px; font-weight: 600; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #1f2937; }}
    a {{ color: #38bdf8; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Relatório Instagram — @{safe(data.get('username', 'N/A'))}</h1>
      <p>Gerado em {safe(summary.get('exported_at'))}</p>
    </div>

    <div class="card">
      <h3>Informações Básicas</h3>
      <div class="grid">
        <div><div class="label">User ID</div><div class="value">{safe(data.get('userID'))}</div></div>
        <div><div class="label">Nome Completo</div><div class="value">{safe(data.get('full_name'))}</div></div>
        <div><div class="label">Verificado</div><div class="value">{'Sim' if data.get('is_verified') else 'Não'}</div></div>
        <div><div class="label">Conta Business</div><div class="value">{'Sim' if data.get('is_business') else 'Não'}</div></div>
        <div><div class="label">Conta Privada</div><div class="value">{'Sim' if data.get('is_private') else 'Não'}</div></div>
      </div>
    </div>

    <div class="card">
      <h3>Estatísticas</h3>
      <div class="grid">
        <div><div class="label">Seguidores</div><div class="value">{safe(data.get('follower_count'))}</div></div>
        <div><div class="label">Seguindo</div><div class="value">{safe(data.get('following_count'))}</div></div>
        <div><div class="label">Posts</div><div class="value">{safe(data.get('media_count'))}</div></div>
        <div><div class="label">IGTV</div><div class="value">{safe(data.get('total_igtv_videos'))}</div></div>
      </div>
    </div>

    <div class="card">
      <h3>Resumo Analítico</h3>
      <div class="grid">
        <div><div class="label">Posts analisados</div><div class="value">{safe(summary.get('engagement', {}).get('posts_analyzed'))}</div></div>
        <div><div class="label">Média de likes</div><div class="value">{safe(summary.get('engagement', {}).get('avg_likes'))}</div></div>
        <div><div class="label">Média de comentários</div><div class="value">{safe(summary.get('engagement', {}).get('avg_comments'))}</div></div>
        <div><div class="label">Engajamento</div><div class="value">{safe(summary.get('engagement', {}).get('engagement_rate'))}%</div></div>
      </div>
      <p><strong>Hashtags:</strong> {safe(hashtags_line)}</p>
      <p><strong>Menções:</strong> {safe(mentions_line)}</p>
    </div>

    <div class="card">
      <h3>Links Públicos</h3>
      <p><strong>Instagram:</strong> <a href="{profile_url}">{profile_url}</a></p>
      <p><strong>URL Externa:</strong> <a href="{external_url}">{external_url or 'N/A'}</a></p>
    </div>

    {osint_html}

    {public_db_html}

    {advanced_html}

    {contact_html}

    {ai_html}

    {recent_posts_html}
  </div>
</body>
</html>
"""
        return html

    def get_user_id(self, username, session_id):
        """Obtém ID do usuário a partir do username"""
        headers = {"User-Agent": "iphone_ua", "x-ig-app-id": "936619743392459"}
        url = f'https://i.instagram.com/api/v1/users/web_profile_info/?username={username}'

        try:
            response = self.request_with_retry(
                "get", url, headers=headers, cookies={'sessionid': session_id}, timeout=30
            )

            if response.status_code == 404:
                return {"id": None, "error": "Usuário não encontrado"}

            data = response.json()
            self.raw_payloads["web_profile_info"] = data
            user_id = data["data"]["user"]["id"]
            return {"id": user_id, "error": None}

        except requests.exceptions.RequestException as e:
            return {"id": None, "error": f"Erro de rede: {str(e)}"}
        except json.JSONDecodeError:
            return {"id": None, "error": "Rate limit atingido ou resposta inválida"}
        except KeyError:
            return {"id": None, "error": "Formato de resposta inválido"}

    def get_user_info(self, user_id, session_id):
        """Obtém informações detalhadas do usuário"""
        headers = {'User-Agent': 'Instagram 64.0.0.14.96'}
        url = f'https://i.instagram.com/api/v1/users/{user_id}/info/'

        try:
            response = self.request_with_retry(
                "get", url, headers=headers, cookies={'sessionid': session_id}, timeout=30
            )

            if response.status_code == 429:
                return {"user": None, "error": "Rate limit atingido"}

            response.raise_for_status()
            data = response.json()
            self.raw_payloads["user_info"] = data

            user_info = data.get("user")
            if not user_info:
                return {"user": None, "error": "Usuário não encontrado"}

            user_info["userID"] = user_id
            return {"user": user_info, "error": None}

        except requests.exceptions.RequestException as e:
            return {"user": None, "error": f"Erro de rede: {str(e)}"}
        except json.JSONDecodeError:
            return {"user": None, "error": "Resposta inválida"}

    def advanced_lookup(self, username):
        """Realiza lookup avançado para informações ofuscadas"""
        data_payload = "signed_body=SIGNATURE." + quote_plus(
            json.dumps({"q": username, "skip_recovery": "1"}, separators=(",", ":"))
        )

        headers = {
            "Accept-Language": "en-US",
            "User-Agent": "Instagram 101.0.0.15.120",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "X-IG-App-ID": "124024574287414",
            "Accept-Encoding": "gzip, deflate",
            "Host": "i.instagram.com",
            "Connection": "keep-alive",
            "Content-Length": str(len(data_payload)),
        }

        try:
            response = self.request_with_retry(
                "post", 'https://i.instagram.com/api/v1/users/lookup/', headers=headers, data=data_payload, timeout=30
            )

            data = response.json()
            self.raw_payloads["advanced_lookup"] = data
            return {"user": data, "error": None}

        except requests.exceptions.RequestException as e:
            return {"user": None, "error": f"Erro de rede: {str(e)}"}
        except json.JSONDecodeError:
            return {"user": None, "error": "Rate limit"}

    def fetch_recent_posts(self, user_id, session_id, max_posts=2000):
        """Coleta informações resumidas dos posts recentes (quando permitido)."""
        headers = {'User-Agent': 'Instagram 64.0.0.14.96'}
        safe_count = max(1, min(int(max_posts or 1), 2000))
        url = f'https://i.instagram.com/api/v1/users/{user_id}/feed/?count={safe_count}'

        try:
            response = self.request_with_retry(
                "get", url, headers=headers, cookies={'sessionid': session_id}, timeout=30
            )
            if response.status_code == 429:
                return {"posts": None, "error": "Rate limit atingido"}

            response.raise_for_status()
            data = response.json()
            self.raw_payloads["recent_posts"] = data

            items = data.get("items", [])
            posts = []
            for item in items:
                posts.append(
                    {
                        "id": item.get("id"),
                        "taken_at": item.get("taken_at"),
                        "like_count": item.get("like_count"),
                        "comment_count": item.get("comment_count"),
                        "caption": (item.get("caption") or {}).get("text"),
                        "media_type": item.get("media_type"),
                        "view_count": item.get("view_count"),
                    }
                )
            return {"posts": posts, "error": None}

        except requests.exceptions.RequestException as e:
            return {"posts": None, "error": f"Erro de rede: {str(e)}"}
        except json.JSONDecodeError:
            return {"posts": None, "error": "Resposta inválida"}

    def download_profile_picture(self, url, username, output_dir):
        """Baixa a foto de perfil em alta resolução."""
        if not url:
            self.show_warning("Nenhuma URL de foto de perfil encontrada")
            return None

        os.makedirs(output_dir, exist_ok=True)
        filename = os.path.join(output_dir, f"{username}_profile.jpg")

        try:
            response = self.request_with_retry("get", url, timeout=30)
            response.raise_for_status()
            with open(filename, "wb") as file_handle:
                file_handle.write(response.content)
            self.show_success(f"Foto de perfil salva em: {filename}")
            return filename
        except requests.exceptions.RequestException as e:
            self.show_error(f"Erro ao baixar a foto de perfil: {str(e)}")
            return None

    def investigate_profile(
        self,
        username,
        session_id,
        include_posts=False,
        check_profile=False,
        use_cache=False,
        check_usernames=False,
        check_public_databases=False,
    ):
        """Executa investigação completa do perfil"""
        try:
            self.log_event(f"Iniciando investigação para @{username}")
            cache_data = self.load_cache() if use_cache else {}
            cache_key = f"profile::{username}"
            if use_cache and cache_key in cache_data:
                cached_item = cache_data[cache_key]
                cache_age = time.time() - cached_item.get("timestamp", 0)
                if cache_age <= self.cache_ttl:
                    self.show_success("Resultado carregado do cache local")
                    self.current_data = cached_item.get("data")
                    self.build_summary(self.current_data or {})
                    return self.current_data

            self.show_progress("Obtendo ID do usuário")
            user_id_data = self.get_user_id(username, session_id)

            if user_id_data.get("error"):
                raise Exception(user_id_data["error"])

            user_id = user_id_data["id"]
            self.show_success(f"ID encontrado: {user_id}")

            time.sleep(1)

            self.show_progress("Coletando informações detalhadas")
            info_data = self.get_user_info(user_id, session_id)

            if info_data.get("error"):
                raise Exception(info_data["error"])

            user_info = info_data["user"]
            self.show_success("Informações básicas coletadas")

            time.sleep(1)

            self.show_progress("Realizando lookup avançado")
            advanced_data = self.advanced_lookup(username)

            if not advanced_data.get("error"):
                self.show_success("Lookup avançado concluído")
            else:
                self.show_warning("Lookup avançado falhou (rate limit)")

            combined_data = {**user_info, **advanced_data.get("user", {})}

            if include_posts:
                self.show_progress("Coletando posts recentes")
                posts_data = self.fetch_recent_posts(user_id, session_id, max_posts=self.max_posts)
                if posts_data.get("error"):
                    self.show_warning("Falha ao coletar posts recentes")
                else:
                    combined_data["recent_posts"] = posts_data.get("posts")

            if check_profile:
                self.show_progress("Validando perfil público")
                combined_data["public_profile_check"] = self.check_profile_url(username)

            if check_usernames:
                self.show_progress("Verificando presença do username em outros serviços")
                combined_data["username_presence"] = self.username_presence_check(username)

            if check_public_databases:
                self.show_progress("Consultando bases públicas OSINT")
                combined_data["public_osint_profiles"] = self.fetch_public_osint_profiles(username)

            self.current_data = combined_data
            self.build_summary(combined_data)
            if use_cache:
                cache_data[cache_key] = {"timestamp": time.time(), "data": combined_data}
                self.save_cache(cache_data)
            return combined_data

        except Exception as e:
            raise Exception(f"Falha na investigação: {str(e)}")

    def display_results(self, data):
        """Exibe os resultados da investigação"""
        self.print_panel(
            ["RESULTADOS DA INVESTIGAÇÃO"],
            color=self.theme["accent"],
            icon="📊",
        )

        self.print_section_title("Informações Básicas", icon="👤")
        print(self.format_kv_line("Username", data.get('username', 'N/A'), self.theme["success"]))
        print(self.format_kv_line("User ID", data.get('userID', 'N/A'), self.theme["success"]))
        print(self.format_kv_line("Nome Completo", data.get('full_name', 'N/A'), self.theme["success"]))
        print(
            self.format_kv_line(
                "Verificado",
                'Sim' if data.get('is_verified') else 'Não',
                self.theme["success"] if data.get('is_verified') else self.theme["danger"],
            )
        )
        print(
            self.format_kv_line(
                "Conta Business",
                'Sim' if data.get('is_business') else 'Não',
                self.theme["success"] if data.get('is_business') else self.theme["danger"],
            )
        )
        print(
            self.format_kv_line(
                "Conta Privada",
                'Sim' if data.get('is_private') else 'Não',
                self.theme["danger"] if data.get('is_private') else self.theme["success"],
            )
        )

        self.print_section_title("Estatísticas", icon="📈")
        print(self.format_kv_line("Seguidores", f"{data.get('follower_count', 'N/A'):,}", self.theme["secondary"]))
        print(self.format_kv_line("Seguindo", f"{data.get('following_count', 'N/A'):,}", self.theme["secondary"]))
        print(self.format_kv_line("Posts", f"{data.get('media_count', 'N/A'):,}", self.theme["secondary"]))
        print(self.format_kv_line("Vídeos IGTV", data.get('total_igtv_videos', 'N/A'), self.theme["secondary"]))

        self.print_section_title("Informações de Contato", icon="📞")
        if data.get('public_email'):
            print(self.format_kv_line("Email Público", data['public_email'], self.theme["success"]))
        if data.get('public_phone_number'):
            phone = f"+{data.get('public_phone_country_code', '')} {data['public_phone_number']}"
            print(self.format_kv_line("Telefone Público", phone, self.theme["success"]))
        if data.get('obfuscated_email'):
            print(self.format_kv_line("Email Ofuscado", data['obfuscated_email'], self.theme["warning"]))
        if data.get('obfuscated_phone'):
            print(self.format_kv_line("Telefone Ofuscado", data['obfuscated_phone'], self.theme["warning"]))
        print(
            self.format_kv_line(
                "WhatsApp Vinculado",
                'Sim' if data.get('is_whatsapp_linked') else 'Não',
                self.theme["success"] if data.get('is_whatsapp_linked') else self.theme["danger"],
            )
        )

        self.print_section_title("Outras Informações", icon="🔗")
        if data.get("username"):
            profile_url = f"https://www.instagram.com/{data.get('username')}/"
            print(self.format_kv_line("Perfil Público", profile_url, self.theme["secondary"]))
        if data.get('external_url'):
            print(self.format_kv_line("URL Externa", data['external_url'], self.theme["secondary"]))
        if data.get('biography'):
            bio = data['biography'][:100] + "..." if len(data.get('biography', '')) > 100 else data.get(
                'biography', ''
            )
            print(self.format_kv_line("Biografia", bio, self.theme["secondary"]))
        if data.get('hd_profile_pic_url_info', {}).get('url'):
            print(
                self.format_kv_line(
                    "Foto de Perfil", data['hd_profile_pic_url_info']['url'], self.theme["secondary"]
                )
            )

        if data.get("recent_posts"):
            self.print_section_title("Posts Recentes", icon="🧾")
            for idx, post in enumerate(data["recent_posts"], start=1):
                post_date = (
                    datetime.fromtimestamp(post["taken_at"]).strftime('%d/%m/%Y %H:%M')
                    if post.get("taken_at")
                    else "N/A"
                )
                details = (
                    f"{post_date} | Likes: {post.get('like_count', 'N/A')} | "
                    f"Comentários: {post.get('comment_count', 'N/A')}"
                )
                print(self.format_kv_line(f"Post {idx}", details, self.theme["secondary"]))

        if data.get("public_profile_check"):
            self.print_section_title("Validação Pública", icon="🌐")
            check = data["public_profile_check"]
            status = check.get("status", "N/A")
            print(self.format_kv_line("Status HTTP", status, self.theme["secondary"]))
            print(self.format_kv_line("URL", check.get("url", "N/A"), self.theme["secondary"]))
            if check.get("error"):
                print(self.format_kv_line("Erro", check["error"], self.theme["warning"]))

        if data.get("username_presence"):
            self.print_section_title("Presença do Username", icon="🧭")
            for item in data["username_presence"]:
                status = item.get("status", "N/A")
                label = f"{item.get('service', 'Serviço')}"
                details = f"{item.get('url')} | Status: {status}"
                print(self.format_kv_line(label, details, self.theme["secondary"]))
                if item.get("error"):
                    print(self.format_kv_line("Erro", item["error"], self.theme["warning"]))

        if data.get("public_osint_profiles"):
            self.print_section_title("Bases Públicas", icon="🧩")
            for entry in data["public_osint_profiles"]:
                source = entry.get("source", "Fonte")
                confidence = entry.get("confidence", "N/A")
                url = entry.get("url", "N/A")
                print(self.format_kv_line(source, f"{url} | Confiança: {confidence}", self.theme["success"]))
                summary = entry.get("summary", {})
                for key, value in summary.items():
                    print(self.format_kv_line(f"↳ {key}", self.truncate_value(value), self.theme["secondary"]))

        if self.current_summary:
            summary = self.current_summary
            engagement = summary.get("engagement", {})
            self.print_section_title("Resumo Analítico", icon="📌")
            print(self.format_kv_line("Posts analisados", engagement.get('posts_analyzed', 0), self.theme["secondary"]))
            print(self.format_kv_line("Média de likes", engagement.get('avg_likes', 0), self.theme["secondary"]))
            print(self.format_kv_line("Média de comentários", engagement.get('avg_comments', 0), self.theme["secondary"]))
            print(
                self.format_kv_line(
                    "Taxa de engajamento",
                    f"{engagement.get('engagement_rate', 0)}%",
                    self.theme["secondary"],
                )
            )

            top_hashtags = summary.get("top_hashtags", [])
            if top_hashtags:
                hashtags_line = ", ".join([f"#{tag} ({count})" for tag, count in top_hashtags])
                print(self.format_kv_line("Hashtags mais usadas", hashtags_line, self.theme["success"]))

            top_mentions = summary.get("top_mentions", [])
            if top_mentions:
                mentions_line = ", ".join([f"@{handle} ({count})" for handle, count in top_mentions])
                print(self.format_kv_line("Menções mais comuns", mentions_line, self.theme["success"]))

            osint_links = summary.get("osint_links", {})
            if osint_links:
                self.print_section_title("Recursos OSINT", icon="🗂️")
                for key, url in osint_links.items():
                    label = key.replace("_", " ").title()
                    print(self.format_kv_line(label, url, self.theme["secondary"]))

            advanced_links = summary.get("advanced_search_links", {})
            if advanced_links:
                self.print_section_title("Consultas Avançadas", icon="🔎")
                for key, url in advanced_links.items():
                    label = key.replace("_", " ").title()
                    print(self.format_kv_line(label, url, self.theme["secondary"]))

            contact_links = summary.get("contact_lookup_links", {})
            if contact_links:
                self.print_section_title("Bases de Contato", icon="📇")
                for key, url in contact_links.items():
                    label = key.replace("_", " ").title()
                    print(self.format_kv_line(label, url, self.theme["secondary"]))

            ai_score = summary.get("ai_score")
            if ai_score is not None:
                self.print_section_title("IA Treinável", icon="🤖")
                print(self.format_kv_line("Pontuação IA", ai_score, self.theme["success"]))

        self.print_panel(
            [f"Investigação concluída em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"],
            color=self.theme["accent"],
            icon="⏰",
        )

    def export_data(self, data, format_type, filename=None, output_dir="."):
        """Exporta dados em diferentes formatos"""
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            username = data.get('username', 'unknown')
            filename = f"instagram_{username}_{timestamp}"

        self.ensure_output_dir(output_dir)

        try:
            if format_type.lower() == 'json':
                filename = os.path.join(output_dir, f"{filename}.json")
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)

            elif format_type.lower() == 'csv':
                filename = os.path.join(output_dir, f"{filename}.csv")
                with open(filename, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Campo', 'Valor'])

                    for key, value in data.items():
                        if isinstance(value, dict):
                            continue
                        writer.writerow([key, str(value)])

            elif format_type.lower() == 'md':
                filename = os.path.join(output_dir, f"{filename}.md")
                markdown_lines = [
                    f"# Relatório de Investigação - @{data.get('username', 'N/A')}",
                    "",
                    f"**User ID:** {data.get('userID', 'N/A')}",
                    f"**Nome Completo:** {data.get('full_name', 'N/A')}",
                    f"**Verificado:** {'Sim' if data.get('is_verified') else 'Não'}",
                    f"**Conta Business:** {'Sim' if data.get('is_business') else 'Não'}",
                    f"**Conta Privada:** {'Sim' if data.get('is_private') else 'Não'}",
                    "",
                    "## Estatísticas",
                    f"- Seguidores: {data.get('follower_count', 'N/A')}",
                    f"- Seguindo: {data.get('following_count', 'N/A')}",
                    f"- Posts: {data.get('media_count', 'N/A')}",
                    f"- Vídeos IGTV: {data.get('total_igtv_videos', 'N/A')}",
                    "",
                    "## Contato",
                ]
                if data.get('public_email'):
                    markdown_lines.append(f"- Email Público: {data['public_email']}")
                if data.get('public_phone_number'):
                    phone = f"+{data.get('public_phone_country_code', '')} {data['public_phone_number']}"
                    markdown_lines.append(f"- Telefone Público: {phone}")
                if data.get('obfuscated_email'):
                    markdown_lines.append(f"- Email Ofuscado: {data['obfuscated_email']}")
                if data.get('obfuscated_phone'):
                    markdown_lines.append(f"- Telefone Ofuscado: {data['obfuscated_phone']}")
                markdown_lines.append(
                    f"- WhatsApp Vinculado: {'Sim' if data.get('is_whatsapp_linked') else 'Não'}"
                )

                markdown_lines.extend(["", "## Links", ""])
                if data.get('username'):
                    markdown_lines.append(f"- Perfil Público: https://www.instagram.com/{data['username']}/")
                if data.get('external_url'):
                    markdown_lines.append(f"- URL Externa: {data['external_url']}")
                if data.get('biography'):
                    markdown_lines.append(f"- Biografia: {data.get('biography', '')}")
                if data.get('hd_profile_pic_url_info', {}).get('url'):
                    markdown_lines.append(f"- Foto de Perfil: {data['hd_profile_pic_url_info']['url']}")

                if data.get("public_osint_profiles"):
                    markdown_lines.extend(["", "## Bases Públicas", ""])
                    for entry in data["public_osint_profiles"]:
                        markdown_lines.append(
                            f"- {entry.get('source', 'Fonte')} ({entry.get('confidence', 'N/A')}): "
                            f"{entry.get('url', 'N/A')}"
                        )
                        summary = entry.get("summary", {})
                        for key, value in summary.items():
                            markdown_lines.append(f"  - {key}: {self.truncate_value(value)}")

                if data.get("recent_posts"):
                    markdown_lines.extend(["", "## Posts Recentes", ""])
                    for post in data["recent_posts"]:
                        post_date = (
                            datetime.fromtimestamp(post["taken_at"]).strftime('%d/%m/%Y %H:%M')
                            if post.get("taken_at")
                            else "N/A"
                        )
                        markdown_lines.append(
                            f"- {post_date} | Likes: {post.get('like_count', 'N/A')} | "
                            f"Comentários: {post.get('comment_count', 'N/A')}"
                        )

                if self.current_summary:
                    summary = self.current_summary
                    engagement = summary.get("engagement", {})
                    markdown_lines.extend(["", "## Resumo Analítico", ""])
                    markdown_lines.append(f"- Posts analisados: {engagement.get('posts_analyzed', 0)}")
                    markdown_lines.append(f"- Média de likes: {engagement.get('avg_likes', 0)}")
                    markdown_lines.append(f"- Média de comentários: {engagement.get('avg_comments', 0)}")
                    markdown_lines.append(
                        f"- Taxa de engajamento estimada: {engagement.get('engagement_rate', 0)}%"
                    )
                    if summary.get("top_hashtags"):
                        hashtags_line = ", ".join([f"#{tag} ({count})" for tag, count in summary["top_hashtags"]])
                        markdown_lines.append(f"- Hashtags mais usadas: {hashtags_line}")
                    if summary.get("top_mentions"):
                        mentions_line = ", ".join(
                            [f"@{handle} ({count})" for handle, count in summary["top_mentions"]]
                        )
                        markdown_lines.append(f"- Menções mais comuns: {mentions_line}")

                    if summary.get("osint_links"):
                        markdown_lines.extend(["", "## Recursos OSINT", ""])
                        for key, url in summary["osint_links"].items():
                            label = key.replace("_", " ").title()
                            markdown_lines.append(f"- {label}: {url}")

                    if summary.get("advanced_search_links"):
                        markdown_lines.extend(["", "## Consultas Avançadas", ""])
                        for key, url in summary["advanced_search_links"].items():
                            label = key.replace("_", " ").title()
                            markdown_lines.append(f"- {label}: {url}")

                    if summary.get("contact_lookup_links"):
                        markdown_lines.extend(["", "## Bases de Contato", ""])
                        for key, url in summary["contact_lookup_links"].items():
                            label = key.replace("_", " ").title()
                            markdown_lines.append(f"- {label}: {url}")

                    if summary.get("ai_score") is not None:
                        markdown_lines.extend(["", "## IA Treinável", ""])
                        markdown_lines.append(f"- Pontuação IA: {summary.get('ai_score')}")

                markdown_lines.extend(["", f"_Relatório gerado em {datetime.now().isoformat()}_"])

                with open(filename, 'w', encoding='utf-8') as f:
                    f.write("\n".join(markdown_lines))

            elif format_type.lower() == 'html':
                filename = os.path.join(output_dir, f"{filename}.html")
                html_content = self.build_html_report(data)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(html_content)

            else:
                self.show_error("Formato inválido! Use 'json', 'csv', 'md' ou 'html'")
                return None

            self.show_success(f"Dados exportados para: {filename}")
            return filename

        except Exception as e:
            self.show_error(f"Erro ao exportar: {str(e)}")
            return None

    def export_summary(self, output_dir, filename=None):
        """Exporta um resumo analítico em JSON."""
        if not self.current_summary:
            self.show_warning("Nenhum resumo disponível para exportar")
            return None

        self.ensure_output_dir(output_dir)
        if not filename:
            filename = f"summary_{self.current_summary.get('username', 'instagram_user')}"
        path = os.path.join(output_dir, f"{filename}.json")
        try:
            with open(path, "w", encoding="utf-8") as file_handle:
                json.dump(self.current_summary, file_handle, ensure_ascii=False, indent=2)
            self.show_success(f"Resumo exportado em: {path}")
            return path
        except Exception as e:
            self.show_error(f"Erro ao exportar resumo: {str(e)}")
            return None

    def export_raw_payloads(self, output_dir, username):
        """Exporta payloads brutos das requisições para auditoria."""
        if not self.raw_payloads:
            self.show_warning("Nenhum payload bruto disponível para exportar")
            return None

        self.ensure_output_dir(output_dir)
        filename = os.path.join(
            output_dir, f"raw_payloads_{username}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        try:
            with open(filename, "w", encoding="utf-8") as file_handle:
                json.dump(self.raw_payloads, file_handle, ensure_ascii=False, indent=2)
            self.show_success(f"Payloads brutos exportados em: {filename}")
            return filename
        except Exception as e:
            self.show_error(f"Erro ao exportar payloads: {str(e)}")
            return None

    def interactive_mode(self):
        """Modo interativo da aplicação"""
        self.print_banner()

        while True:
            self.print_menu(
                [
                    (1, "Nova investigação"),
                    (2, "Ver tutorial (como obter Session ID)"),
                    (3, "Exportar última investigação"),
                    (4, "Baixar foto de perfil da última investigação"),
                    (5, "Exportar payloads brutos"),
                    (6, "Exportar resumo analítico"),
                    (7, "Treinar IA (label manual)"),
                    (8, "Treinar IA com CSV"),
                    (9, "Auto Pilot (investigação completa)"),
                    (10, "Sair"),
                ]
            )

            choice = input(f"\n{Colors.OKGREEN}Escolha uma opção (1-10): {Colors.ENDC}").strip()

            if choice == '1':
                try:
                    username, session_id = self.get_user_input()
                    print(f"\n{Colors.BOLD}🔍 Iniciando investigação de: @{username}{Colors.ENDC}")

                    include_posts = (
                        input(f"{Colors.OKGREEN}Coletar posts recentes? (s/N): {Colors.ENDC}")
                        .strip()
                        .lower()
                        in ['s', 'sim', 'y', 'yes']
                    )
                    if include_posts:
                        max_posts_input = input(
                            f"{Colors.OKGREEN}Quantidade de posts (padrão: {self.max_posts}): {Colors.ENDC}"
                        ).strip()
                        if max_posts_input.isdigit():
                            self.max_posts = int(max_posts_input)

                    check_profile = (
                        input(f"{Colors.OKGREEN}Validar perfil público? (s/N): {Colors.ENDC}")
                        .strip()
                        .lower()
                        in ['s', 'sim', 'y', 'yes']
                    )

                    check_usernames = (
                        input(f"{Colors.OKGREEN}Checar username em outros serviços? (s/N): {Colors.ENDC}")
                        .strip()
                        .lower()
                        in ['s', 'sim', 'y', 'yes']
                    )

                    check_public_databases = (
                        input(f"{Colors.OKGREEN}Consultar bases públicas OSINT? (s/N): {Colors.ENDC}")
                        .strip()
                        .lower()
                        in ['s', 'sim', 'y', 'yes']
                    )

                    use_cache = (
                        input(f"{Colors.OKGREEN}Usar cache local para agilizar? (s/N): {Colors.ENDC}")
                        .strip()
                        .lower()
                        in ['s', 'sim', 'y', 'yes']
                    )
                    if use_cache and not self.cache_path:
                        self.cache_path = "instagram_cache.json"

                    data = self.investigate_profile(
                        username,
                        session_id,
                        include_posts=include_posts,
                        check_profile=check_profile,
                        use_cache=use_cache,
                        check_usernames=check_usernames,
                        check_public_databases=check_public_databases,
                    )
                    self.display_results(data)

                    export = (
                        input(f"\n{Colors.OKGREEN}Deseja exportar os dados? (s/N): {Colors.ENDC}")
                        .strip()
                        .lower()
                    )
                    if export in ['s', 'sim', 'y', 'yes']:
                        format_choice = (
                            input(f"{Colors.OKGREEN}Formato (json/csv/md/html): {Colors.ENDC}")
                            .strip()
                            .lower()
                        )
                        if format_choice in ['json', 'csv', 'md', 'html']:
                            output_dir = input(
                                f"{Colors.OKGREEN}Diretório de saída (padrão: .): {Colors.ENDC}"
                            ).strip() or "."
                            self.export_data(data, format_choice, output_dir=output_dir)

                    download_pic = (
                        input(
                            f"{Colors.OKGREEN}Deseja baixar a foto de perfil agora? (s/N): {Colors.ENDC}"
                        )
                        .strip()
                        .lower()
                    )
                    if download_pic in ['s', 'sim', 'y', 'yes']:
                        output_dir = input(
                            f"{Colors.OKGREEN}Diretório de saída (padrão: .): {Colors.ENDC}"
                        ).strip() or "."
                        self.download_profile_picture(
                            data.get('hd_profile_pic_url_info', {}).get('url'),
                            data.get('username', username),
                            output_dir,
                        )

                    export_raw = (
                        input(f"{Colors.OKGREEN}Exportar payloads brutos? (s/N): {Colors.ENDC}")
                        .strip()
                        .lower()
                    )
                    if export_raw in ['s', 'sim', 'y', 'yes']:
                        output_dir = input(
                            f"{Colors.OKGREEN}Diretório de saída (padrão: .): {Colors.ENDC}"
                        ).strip() or "."
                        self.export_raw_payloads(output_dir, data.get('username', username))

                    export_summary = (
                        input(f"{Colors.OKGREEN}Exportar resumo analítico? (s/N): {Colors.ENDC}")
                        .strip()
                        .lower()
                    )
                    if export_summary in ['s', 'sim', 'y', 'yes']:
                        output_dir = input(
                            f"{Colors.OKGREEN}Diretório de saída (padrão: .): {Colors.ENDC}"
                        ).strip() or "."
                        self.export_summary(output_dir)

                except Exception as e:
                    self.show_error(str(e))

            elif choice == '2':
                self.print_tutorial()

            elif choice == '3':
                if self.current_data:
                    format_choice = (
                        input(f"{Colors.OKGREEN}Formato (json/csv/md/html): {Colors.ENDC}")
                        .strip()
                        .lower()
                    )
                    if format_choice in ['json', 'csv', 'md', 'html']:
                        output_dir = input(
                            f"{Colors.OKGREEN}Diretório de saída (padrão: .): {Colors.ENDC}"
                        ).strip() or "."
                        self.export_data(self.current_data, format_choice, output_dir=output_dir)
                    else:
                        self.show_error("Formato inválido! Use 'json', 'csv', 'md' ou 'html'")
                else:
                    self.show_warning("Nenhuma investigação realizada ainda!")

            elif choice == '4':
                if self.current_data:
                    output_dir = input(
                        f"{Colors.OKGREEN}Diretório de saída (padrão: .): {Colors.ENDC}"
                    ).strip() or "."
                    self.download_profile_picture(
                        self.current_data.get('hd_profile_pic_url_info', {}).get('url'),
                        self.current_data.get('username', 'instagram_user'),
                        output_dir,
                    )
                else:
                    self.show_warning("Nenhuma investigação realizada ainda!")

            elif choice == '5':
                if self.current_data:
                    output_dir = input(
                        f"{Colors.OKGREEN}Diretório de saída (padrão: .): {Colors.ENDC}"
                    ).strip() or "."
                    self.export_raw_payloads(output_dir, self.current_data.get('username', 'instagram_user'))
                else:
                    self.show_warning("Nenhuma investigação realizada ainda!")

            elif choice == '6':
                if self.current_data:
                    output_dir = input(
                        f"{Colors.OKGREEN}Diretório de saída (padrão: .): {Colors.ENDC}"
                    ).strip() or "."
                    self.export_summary(output_dir)
                else:
                    self.show_warning("Nenhuma investigação realizada ainda!")

            elif choice == '7':
                if self.current_data:
                    label_input = input(
                        f"{Colors.OKGREEN}Informe o label (ex: 0-10): {Colors.ENDC}"
                    ).strip()
                    try:
                        label = float(label_input)
                        result = self.ai_train(self.current_data, label)
                        self.show_success(
                            f"Modelo atualizado. Score anterior: {result['score_before']} | Erro: {result['error']}"
                        )
                    except ValueError:
                        self.show_error("Label inválido.")
                else:
                    self.show_warning("Nenhuma investigação realizada ainda!")

            elif choice == '8':
                csv_path = input(
                    f"{Colors.OKGREEN}Caminho do CSV de treino: {Colors.ENDC}"
                ).strip()
                min_rows_input = input(
                    f"{Colors.OKGREEN}Mínimo de linhas (padrão: 100000): {Colors.ENDC}"
                ).strip()
                max_rows_input = input(
                    f"{Colors.OKGREEN}Máximo de linhas (padrão: 5000000): {Colors.ENDC}"
                ).strip()
                min_rows = 100000
                if min_rows_input.isdigit():
                    min_rows = int(min_rows_input)
                max_rows = 5000000
                if max_rows_input.isdigit():
                    max_rows = int(max_rows_input)
                result = self.ai_train_from_csv(csv_path, min_rows=min_rows, max_rows=max_rows)
                if result.get("error"):
                    self.show_error(result["error"])
                else:
                    self.show_success(f"Linhas treinadas: {result.get('updated', 0)}")

            elif choice == '9':
                try:
                    username, session_id = self.get_user_input()
                    print(f"\n{Colors.BOLD}🤖 Auto Pilot ativado para: @{username}{Colors.ENDC}")
                    data = self.investigate_profile(
                        username,
                        session_id,
                        include_posts=True,
                        check_profile=True,
                        use_cache=True,
                        check_usernames=True,
                        check_public_databases=True,
                    )
                    self.display_results(data)
                except Exception as e:
                    self.show_error(str(e))

            elif choice == '10':
                print(f"\n{Colors.OKGREEN}👋 Obrigado por usar o Instagram Investigator!{Colors.ENDC}")
                break

            else:
                self.show_error("Opção inválida! Escolha entre 1-10.")


def main():
    parser = argparse.ArgumentParser(description='Instagram Investigator - Ferramenta OSINT Simplificada')
    parser.add_argument('-u', '--username', help='Username do Instagram (sem @)')
    parser.add_argument('-s', '--sessionid', help='Session ID do Instagram')
    parser.add_argument('-o', '--output', help='Arquivo de saída (sem extensão)')
    parser.add_argument(
        '-f',
        '--format',
        choices=['json', 'csv', 'md', 'html'],
        default='json',
        help='Formato de exportação',
    )
    parser.add_argument('--tutorial', action='store_true', help='Mostra tutorial para obter Session ID')
    parser.add_argument('--download-pic', action='store_true', help='Baixa a foto de perfil em alta resolução')
    parser.add_argument('--output-dir', default='.', help='Diretório de saída dos arquivos')
    parser.add_argument('--save-raw', action='store_true', help='Salva payloads brutos para auditoria')
    parser.add_argument('--include-posts', action='store_true', help='Inclui posts recentes quando possível')
    parser.add_argument('--max-posts', type=int, default=2000, help='Quantidade máxima de posts recentes')
    parser.add_argument('--export-summary', action='store_true', help='Salva um resumo analítico em JSON')
    parser.add_argument('--check-profile', action='store_true', help='Valida se o perfil público responde')
    parser.add_argument('--check-usernames', action='store_true', help='Verifica presença do username em outros serviços')
    parser.add_argument(
        '--check-public-databases',
        action='store_true',
        help='Consulta bases públicas OSINT para o username',
    )
    parser.add_argument('--use-cache', action='store_true', help='Usa cache local para resultados')
    parser.add_argument('--cache-path', default='instagram_cache.json', help='Caminho do cache local')
    parser.add_argument('--cache-ttl', type=int, default=3600, help='Tempo de vida do cache (segundos)')
    parser.add_argument('--log-file', default='instagram_investigator.log', help='Arquivo de log local')
    parser.add_argument('--ai-model', default='investigator_model.json', help='Arquivo do modelo treinável')
    parser.add_argument('--ai-train-label', type=float, help='Treina IA com label único (0-10)')
    parser.add_argument('--ai-train-csv', help='CSV para treinamento em lote do modelo IA')
    parser.add_argument('--ai-learning-rate', type=float, default=0.01, help='Taxa de aprendizado da IA')
    parser.add_argument('--ai-train-min-rows', type=int, default=100000, help='Mínimo de linhas para treino IA')
    parser.add_argument('--ai-train-max-rows', type=int, default=5000000, help='Máximo de linhas para treino IA')
    parser.add_argument('--auto-pilot', action='store_true', help='Executa investigação completa automaticamente')

    args = parser.parse_args()

    app = InstagramInvestigatorCLI()
    app.cache_path = args.cache_path
    app.cache_ttl = args.cache_ttl
    app.max_posts = args.max_posts
    app.ai_model_path = args.ai_model
    app.load_ai_model()
    if args.log_file:
        app.setup_logger(args.log_file)

    if args.tutorial:
        app.print_banner()
        app.print_tutorial()
        return

    if args.username and args.sessionid:
        app.print_banner()
        app.cache_path = args.cache_path
        app.cache_ttl = args.cache_ttl
        app.max_posts = args.max_posts
        app.ai_model_path = args.ai_model
        app.load_ai_model()
        if args.log_file:
            app.setup_logger(args.log_file)

        try:
            username = args.username.lstrip('@')
            if not app.is_valid_username(username):
                app.show_error("Username inválido! Use apenas letras, números, pontos e underscores.")
                sys.exit(1)

            print(f"\n{Colors.BOLD}🔍 Investigando: @{username}{Colors.ENDC}")

            include_posts = args.include_posts or args.auto_pilot
            check_profile = args.check_profile or args.auto_pilot
            check_usernames = args.check_usernames or args.auto_pilot
            check_public_databases = args.check_public_databases or args.auto_pilot
            use_cache = args.use_cache or args.auto_pilot

            data = app.investigate_profile(
                username,
                args.sessionid,
                include_posts=include_posts,
                check_profile=check_profile,
                use_cache=use_cache,
                check_usernames=check_usernames,
                check_public_databases=check_public_databases,
            )
            app.display_results(data)

            if args.ai_train_label is not None:
                train_result = app.ai_train(data, args.ai_train_label, learning_rate=args.ai_learning_rate)
                app.show_success(
                    f"Treino IA aplicado. Score anterior: {train_result['score_before']} | "
                    f"Erro: {train_result['error']}"
                )

            if args.ai_train_csv:
                batch_result = app.ai_train_from_csv(
                    args.ai_train_csv,
                    learning_rate=args.ai_learning_rate,
                    min_rows=args.ai_train_min_rows,
                    max_rows=args.ai_train_max_rows,
                )
                if batch_result.get("error"):
                    app.show_warning(batch_result["error"])
                else:
                    app.show_success(f"Linhas treinadas: {batch_result.get('updated', 0)}")

            if args.output:
                app.export_data(data, args.format, args.output, output_dir=args.output_dir)
            else:
                export = (
                    input(f"\n{Colors.OKGREEN}Deseja exportar os dados? (s/N): {Colors.ENDC}")
                    .strip()
                    .lower()
                )
                if export in ['s', 'sim', 'y', 'yes']:
                    app.export_data(data, args.format, output_dir=args.output_dir)

            if args.download_pic:
                app.download_profile_picture(
                    data.get('hd_profile_pic_url_info', {}).get('url'),
                    data.get('username', username),
                    args.output_dir,
                )

            if args.save_raw:
                app.export_raw_payloads(args.output_dir, data.get('username', username))

            if args.export_summary:
                app.export_summary(args.output_dir)

        except Exception as e:
            app.show_error(str(e))
            sys.exit(1)
    else:
        app.interactive_mode()


if __name__ == "__main__":
    main()
