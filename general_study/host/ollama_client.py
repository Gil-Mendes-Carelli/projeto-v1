from dataclasses import dataclass
import ollama
from logger.logger_config import log
from logger.txt_logger import setup_txt_logger
from pathlib import Path

from .llm_host import HostClient

# Setup json logger
log_file_path = Path(__file__).parent / "ollama-client-log.txt"
txt_logger = setup_txt_logger(__name__, log_file_path)

# Client's configs
model_parameter_config: dict[str, float] = {
    "temperature": 0.2,
    "top_p": 0.9,
    "repeat_penalty": 1.1
}




class OllamaConnectionError(Exception):
    pass


class OllamaClient(HostClient):

    _client: ollama.Client | None
    model_parameter_config: dict[str, float] | None

    def __init__(self, configs: dict[str, float] | None = model_parameter_config) -> None:
        self._client: ollama.Client = None
        self.model_parameter_config = configs

    def connect_to_host(self, host_url: str) -> "OllamaClient":
        try:
            self._client = ollama.Client(host=host_url)
            log.info(f"Cliente Ollama conectado com sucesso ao host: {host_url}")
            txt_logger.info(
                {
                    "variable": "connection_status",
                    "value": f"Successfully connected to {host_url}",
                }
            )
            return self
        except Exception as e:
            error_message = f"Não foi possível conectar ao servidor Ollama em {host_url}. Detalhes: {e}"
            log.error(error_message)
            txt_logger.info({"variable": "connection_status", "value": error_message})
            raise OllamaConnectionError(error_message) from e

    def create_model(self, base_model: str, model_name: str, system_role: str) -> None:
        try:
            # modelfile = f"FROM {base_model}\nSYSTEM {system_role}"
            self._client.create(model=model_name, from_=base_model, system=system_role)
            success_message = f"Modelo personalizado '{model_name}' criado com sucesso a partir do modelo base '{base_model}'."
            log.info(success_message)
            txt_logger.info(
                {"variable": "model_creation_status", "value": success_message}
            )
        except Exception as e:
            error_message = f"Erro ao criar o modelo personalizado '{model_name}': {e}"
            log.error(error_message)
            txt_logger.info(
                {"variable": "model_creation_status", "value": error_message}
            )

    def list_models(self) -> str:
        try:
            response = self._client.list()
            if response:
                formatted_output: str = "Resposta completa da API:\n"

                # Simplifying the output to show only model names and sizes
                for model in response["models"]:
                    # Extracting model name and size
                    model_name = model.model
                    model_size = model.size

                    # GB conversion
                    size_gb = model_size / (1024**3) 

                    formatted_output += f"{model_name}\n"
                    formatted_output += f"Tamanho: {size_gb:.2f} GB\n"
                    formatted_output += "\n"

            return formatted_output

        except Exception as e:
            log.error(f"Erro ao listar os modelos: {e}")
            return ""

    def chat(
        self,
        model_name: str,
        messages: list[dict[str, str]],
        think: bool | None = False,
        options: dict[str, float] | None = None,
    ) -> str:
        if options is None:
            options = self.model_parameter_config 
        try:
            log.info(f"Enviando prompt para o modelo '{model_name}'...")
            txt_logger.info(
                {
                    "variable": "chat_status",
                    "value": f"Sending prompt to model '{model_name}'...",
                }
            )
            response = self._client.chat(
                model=model_name, messages=messages, options=options, think=think
            )
            content = response.get("message", {}).get("content", "")
            log.info("Resposta recebida do modelo.")
            txt_logger.info(
                {"variable": "chat_status", "value": "Response received from model."}
            )
            return content
        except Exception as e:
            error_message = f"Erro durante o chat com o modelo '{model_name}': {e}"
            log.error(error_message)
            txt_logger.info({"variable": "chat_status", "value": error_message})
            return ""


def main() -> None:
    pass


if __name__ == "__main__":
    main()
