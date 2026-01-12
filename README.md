# IngestAI - Data Ingestion Platform

📥 **IngestAI** is a data ingestion platform built with Streamlit. It allows users to upload documents, scrape websites, and store the processed data in vector databases (Pinecone or Qdrant) for use with RAG chatbots.

## ✨ Features

### 📄 Document Upload
- **Multi-format support**: PDF, Word (.docx, .doc), Text, Markdown, CSV, JSON
- **Content preview**: View and edit extracted content before saving
- **Chunk configuration**: Customize chunk size and overlap for optimal retrieval

### 🌐 URL Scraping
- **Single URL scraping**: Extract content from any web page
- **Multi-page crawling**: Automatically crawl and extract content from multiple pages
- **Content editing**: Review and edit scraped content before uploading

### 💾 Vector Database Support
- **Qdrant**: Free, open-source, can run locally with Docker
- **Pinecone**: Managed cloud service with easy setup

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- OpenAI API Key
- (Optional) Pinecone API Key or Qdrant instance

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/ingestai.git
cd ingestai
```

2. **Install dependencies**
```bash
pip install -e .
```

Or using pip directly:
```bash
pip install streamlit langchain langchain-openai langchain-community pypdf docx2txt beautifulsoup4 pinecone qdrant-client
```

3. **Set up environment variables** (optional)
Create a `.env` file in the root directory:
```env
OPENAI_API_KEY=your_openai_api_key
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENVIRONMENT=us-east-1
QDRANT_URL=http://localhost:6333
```

### Running the App

```bash
streamlit run main.py
```

The app will be available at `http://localhost:8501`

## 📁 Project Structure

```
IngestAI/
├── main.py                     # Main Streamlit application
├── pyproject.toml              # Project dependencies
├── README.md                   # This file
├── pages/
│   ├── 1_document_upload.py    # Document upload page
│   └── 2_url_scraper.py        # URL scraping page
└── src/
    ├── __init__.py
    ├── config.py               # Configuration classes
    ├── document_loaders.py     # Document processing utilities
    ├── web_scraper.py          # Web scraping utilities
    └── vector_store.py         # Vector database integrations
```

## 🔧 Configuration

### API Keys
Configure your API keys in the sidebar under "⚙️ API Configuration":
- **OpenAI API Key**: Required for embeddings and chat responses
- **Pinecone API Key**: Required if using Pinecone as vector database
- **Qdrant URL**: URL for your Qdrant instance (default: `http://localhost:6333`)

### Vector Database Options
Choose between:
- **Qdrant**: Free, can run locally with Docker
- **Pinecone**: Managed cloud service

### Running Qdrant Locally
```bash
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

## 🎯 Usage Guide

### 1. Configure API Keys
1. Click on "⚙️ API Configuration" in the sidebar
2. Enter your OpenAI API Key
3. Select your preferred vector database and configure its credentials

### 2. Upload Documents or Scrape URLs
**For Documents:**
1. Go to "📄 Document Upload"
2. Upload your files (PDF, Word, Text, etc.)
3. Review and edit the extracted content
4. Click "Upload to Vector Database"

**For URLs:**
1. Go to "🌐 URL Scraper"
2. Enter a URL to scrape or crawl
3. Review and edit the extracted content
4. Click "Upload to Vector Database"

## 🛠️ Technologies Used

- **Frontend**: Streamlit
- **LLM Framework**: LangChain
- **Embeddings**: OpenAI text-embedding-3-small
- **Document Processing**: PyPDF, docx2txt, BeautifulSoup
- **Vector Databases**: Pinecone, Qdrant

## 📝 License

MIT License - feel free to use this project for your own purposes.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Support

For questions or issues, please open an issue on GitHub.
