import os
import asyncio
import speech_recognition as sr
import edge_tts
import pygame
from groq import Groq
from collections import deque

os.environ["GROQ_API_KEY"] = "SUA_CHAVE_API_AQUI"

GATILHOS = ["olá", "ola", "oi", "ei", "jarvis", "assistente", "computador", "bot"]
VOICE = "pt-BR-AntonioNeural"
ALUCINACOES = ["e aí", "e ai", "tchau", "obrigado", "sous-titres", ".", "??", "eu", "você", "you", "am i?"]

try:
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
except:
    exit()

historico = deque(maxlen=20)
historico.append({
    "role": "system", 
    "content": "Você é um assistente útil e amigável. Responda de forma curta e natural. Não use markdown."
})

def gravar_audio():
    r = sr.Recognizer()
    try:
        with sr.Microphone(device_index=1) as source:
            print("\n👂 Ouvindo...")
            r.energy_threshold = 3000  
            r.dynamic_energy_threshold = False 
            try:
                audio = r.listen(source, timeout=3, phrase_time_limit=5)
                with open("temp_input.wav", "wb") as f:
                    f.write(audio.get_wav_data())
                return "temp_input.wav"
            except sr.WaitTimeoutError:
                return None 
    except:
        return None

def transcrever_audio(arquivo):
    if not arquivo: return None
    try:
        file = open(arquivo, "rb")
        transcription = client.audio.transcriptions.create(
            file=(arquivo, file.read()),
            model="whisper-large-v3",
            language="pt",
            prompt="Transcreva apenas a fala clara."
        )
        texto = transcription.text.strip()
        if not texto or len(texto) < 2 or texto.lower() in ALUCINACOES:
            return None
        return texto
    except:
        return None

def obter_resposta_llm(texto_usuario):
    historico.append({"role": "user", "content": texto_usuario})
    try:
        chat_completion = client.chat.completions.create(
            messages=list(historico),
            model="llama-3.3-70b-versatile", 
            temperature=0.6,
            max_tokens=300,
        )
        resposta = chat_completion.choices[0].message.content
        historico.append({"role": "assistant", "content": resposta})
        return resposta
    except:
        return "Erro ao conectar."

async def falar_resposta(texto):
    print(f"🤖 Assistente: {texto}")
    ARQUIVO_AUDIO = "temp_output.mp3"
    try:
        communicate = edge_tts.Communicate(texto, VOICE)
        await communicate.save(ARQUIVO_AUDIO)
        
        pygame.mixer.init()
        pygame.mixer.music.load(ARQUIVO_AUDIO)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)
        pygame.mixer.quit()
        try: os.remove(ARQUIVO_AUDIO)
        except: pass
    except:
        pass

async def main():
    print("--- JARVIS ONLINE ---")
    while True:
        arquivo = gravar_audio()
        if not arquivo: continue
            
        texto = transcrever_audio(arquivo)
        if not texto: continue
        
        print(f"📝 Entendido: '{texto}'")
        texto_lower = texto.lower()
        
        ativado = any(gatilho in texto_lower for gatilho in GATILHOS)
        
        if ativado:
            resposta = obter_resposta_llm(texto)
            await falar_resposta(resposta)
        elif "desligar" in texto_lower:
            break

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass