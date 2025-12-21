# API Documentation

This document describes the API endpoints available for the Andidet.AI application.

## Overview

The application provides two API endpoints for medical image detection:
- `/api/conjunctiva` - For detecting anemia from eye conjunctiva images
- `/api/tongue` - For detecting diabetes from tongue images

## Authentication

All API requests require authentication using an API key that must be set via the `API_AUTH_KEY` environment variable on the server.

## API Endpoints

### 1. Conjunctiva Detection (Anemia)

**Endpoint:** `/api/conjunctiva`  
**Method:** POST  
**Content-Type:** application/json

**Request Schema:**
```json
{
  "authkey": "your-api-key-here",
  "image": "base64-encoded-image-data"
}
```

**Response (Success - 200):**
```json
{
  "verdict": "Normal" or "Anemia",
  "confidence": 0.95
}
```

**Response (Error - 400/401/500):**
```json
{
  "error": "Error message description"
}
```

### 2. Tongue Detection (Diabetes)

**Endpoint:** `/api/tongue`  
**Method:** POST  
**Content-Type:** application/json

**Request Schema:**
```json
{
  "authkey": "your-api-key-here",
  "image": "base64-encoded-image-data"
}
```

**Response (Success - 200):**
```json
{
  "verdict": "Diabetes" or "Nondiabetes",
  "confidence": 0.87
}
```

**Response (Error - 400/401/500):**
```json
{
  "error": "Error message description"
}
```

## Image Format Support

The API accepts base64-encoded images in the following formats:
- PNG
- JPG/JPEG
- WEBP
- HEIC (automatically converted to JPEG)

### Base64 Encoding

Images should be base64-encoded. You can include or exclude the data URI prefix (e.g., `data:image/jpeg;base64,`).

**Example in Python:**
```python
import base64

# Read and encode image
with open('image.jpg', 'rb') as f:
    image_base64 = base64.b64encode(f.read()).decode('utf-8')
```

**Example in JavaScript:**
```javascript
// Using FileReader API
const reader = new FileReader();
reader.onloadend = function() {
    const base64String = reader.result.split(',')[1];
    // Use base64String in your API request
};
reader.readAsDataURL(file);
```

## Error Codes

- `400 Bad Request` - Invalid request format, missing fields, or invalid image data
- `401 Unauthorized` - Invalid or missing authentication key
- `500 Internal Server Error` - Server-side error during prediction

## Usage Example

### Python Example
```python
import requests
import base64

# Configuration
API_URL = "http://localhost:5005/api/conjunctiva"
API_KEY = "your-api-key-here"

# Read and encode image
with open('eye_image.jpg', 'rb') as f:
    image_base64 = base64.b64encode(f.read()).decode('utf-8')

# Make API request
payload = {
    "authkey": API_KEY,
    "image": image_base64
}

response = requests.post(API_URL, json=payload)

if response.status_code == 200:
    result = response.json()
    print(f"Verdict: {result['verdict']}")
    print(f"Confidence: {result['confidence']:.2%}")
else:
    print(f"Error: {response.json()['error']}")
```

### cURL Example
```bash
# First, encode your image to base64
IMAGE_BASE64=$(base64 -w 0 image.jpg)

# Make the API request
curl -X POST http://localhost:5005/api/tongue \
  -H "Content-Type: application/json" \
  -d "{\"authkey\":\"your-api-key-here\",\"image\":\"$IMAGE_BASE64\"}"
```

## Security Notes

1. **API Key:** The API key should be kept secret and stored as an environment variable (`API_AUTH_KEY`)
2. **HTTPS:** In production, always use HTTPS to encrypt data in transit
3. **Rate Limiting:** Consider implementing rate limiting for production use
4. **Input Validation:** The API validates image data and handles errors gracefully

## Environment Setup

To run the server with API authentication:

```bash
export API_AUTH_KEY="your-secure-api-key"
python3 app.py
```

The server will run on `http://127.0.0.1:5005` by default.
