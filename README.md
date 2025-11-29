# Healthcare Chatbot - Aurangabad Doctors

A Flask-based healthcare chatbot that provides medical advice and doctor recommendations for Aurangabad city. The chatbot uses LangChain with Groq's LLaMA model to provide contextual healthcare assistance and can analyze medical reports.

## Features

- 🤖 **AI-Powered Chat**: Conversational healthcare assistant with memory
- 👨‍⚕️ **Doctor Recommendations**: Smart doctor search by specialization and symptoms
- 📄 **Medical Report Analysis**: PDF and image analysis capabilities
- 🔍 **Advanced Search**: Search doctors by specialization, location, and ratings
- 💬 **Context-Aware**: Maintains conversation history for better responses
- 📱 **Responsive Design**: Mobile-friendly web interface

## Tech Stack

- **Backend**: Flask (Python)
- **AI/ML**: LangChain, Groq LLaMA-3.1-8b-instant
- **Data Processing**: Pandas, PyPDF2, PIL
- **Frontend**: HTML, CSS, JavaScript
- **Environment**: dotenv for configuration

## Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd "healthcare chatbot 2"
```

2. **Create virtual environment**
```bash
python -m venv venv
venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
Create a `.env` file in the root directory:
```env
GROQ_API_KEY=your_groq_api_key_here
```

5. **Run the application**
```bash
python app.py
```

## Usage

Navigate to `http://localhost:5000` and start chatting with the healthcare assistant!

## Disclaimer

⚠️ **Important**: This chatbot provides general health information only and should not replace professional medical advice.
