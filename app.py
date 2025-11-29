import os
from dotenv import load_dotenv
import pandas as pd
from flask import Flask, render_template, request, jsonify
from langchain.chains import ConversationChain
from langchain.chains.conversation.memory import ConversationBufferWindowMemory
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
import PyPDF2
from PIL import Image
import re

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)

# Load and clean the dataset
doctors_df = pd.read_csv('data/aurangabad_doctors_final_merged.csv')

# Clean and process the doctor data
def clean_doctor_data(df):
    """Clean and process the doctor dataset"""
    # Fill NaN values
    df = df.fillna('')
    
    # Clean column names
    df.columns = df.columns.str.strip()
    
    # Create a comprehensive doctor list
    doctors_list = []
    
    for _, row in df.iterrows():
        # Skip completely empty rows
        if not any(str(row[col]).strip() for col in df.columns):
            continue
            
        # Extract doctor information
        name = str(row.get('Name', '')).strip()
        if not name or name == 'nan':
            continue
            
        # Determine specialization
        specialization = str(row.get('Specialization', '')).strip()
        if not specialization or specialization == 'nan':
            # Try to infer specialization from name or clinic name
            name_lower = name.lower()
            if any(keyword in name_lower for keyword in ['heart', 'cardio', 'cardiac']):
                specialization = 'Cardiology'
            elif any(keyword in name_lower for keyword in ['eye', 'ophthal', 'netralaya']):
                specialization = 'Ophthalmology'
            elif any(keyword in name_lower for keyword in ['derma', 'skin', 'hair']):
                specialization = 'Dermatology'
            elif any(keyword in name_lower for keyword in ['ortho', 'bone', 'joint']):
                specialization = 'Orthopedics'
            elif any(keyword in name_lower for keyword in ['neuro', 'brain']):
                specialization = 'Neurology'
            elif any(keyword in name_lower for keyword in ['psych', 'mental']):
                specialization = 'Psychiatry'
            elif any(keyword in name_lower for keyword in ['gyne', 'women', 'obstetric']):
                specialization = 'Gynecology'
            elif any(keyword in name_lower for keyword in ['pediatric', 'child']):
                specialization = 'Pediatrics'
            elif any(keyword in name_lower for keyword in ['ent', 'ear', 'nose', 'throat']):
                specialization = 'ENT'
            elif any(keyword in name_lower for keyword in ['diabetes', 'diabetology']):
                specialization = 'Diabetology'
            elif any(keyword in name_lower for keyword in ['cancer', 'oncology']):
                specialization = 'Oncology'
            elif any(keyword in name_lower for keyword in ['plastic', 'cosmetic']):
                specialization = 'Plastic Surgery'
            elif 'hospital' in name_lower or 'clinic' in name_lower:
                specialization = 'Multi-Specialty'
            else:
                specialization = 'General Medicine'
        
        # Extract other information
        address = str(row.get('Address', '')).strip()
        location = str(row.get('Location', '')).strip()
        if not location or location == 'nan':
            location = address if address and address != 'nan' else 'Aurangabad'
            
        clinic = str(row.get('Clinic/Hospital', '')).strip()
        if not clinic or clinic == 'nan':
            clinic = name if 'hospital' in name.lower() or 'clinic' in name.lower() else 'Private Practice'
            
        phone = str(row.get('Phone', '')).strip()
        if not phone or phone == 'nan' or phone == 'Show Number':
            phone = 'Contact clinic'
            
        availability = str(row.get('Availability', '')).strip()
        if not availability or availability == 'nan':
            availability = 'Contact for availability'
            
        # Clean and convert ratings
        rating = 0
        try:
            rating = float(row.get('Rating', 0)) if row.get('Rating') else 0
        except:
            rating = 0
            
        # Clean and convert experience
        experience = 0
        exp_years = row.get('Years of Experience', row.get('Experience (Years)', 0))
        if exp_years:
            try:
                experience = float(exp_years)
            except:
                # Try to extract years from text
                exp_text = str(exp_years).lower()
                if 'year' in exp_text:
                    import re
                    years = re.findall(r'(\d+)', exp_text)
                    if years:
                        experience = float(years[0])
        
        # Clean consultation fee
        fee = str(row.get('Consultation Fee (₹)', '')).strip()
        if not fee or fee == 'nan':
            fee = 'Contact for fees'
            
        # Create doctor record
        doctor = {
            'name': name,
            'specialization': specialization,
            'location': location,
            'clinic': clinic,
            'phone': phone,
            'availability': availability,
            'rating': rating,
            'experience': experience,
            'fee': fee,
            'address': address
        }
        
        doctors_list.append(doctor)
    
    return doctors_list

# Process the doctor data
doctors_list = clean_doctor_data(doctors_df)
print(f"Loaded {len(doctors_list)} doctors from CSV file")

# --- Optimized Conversation Memory ---
# Increased memory window to maintain context for 10+ chats
conversation_memory = ConversationBufferWindowMemory(k=10, return_messages=True)

# Initialize Groq LangChain chat object
groq_chat = ChatGroq(
    model_name="llama-3.1-8b-instant",
    temperature=0.3,  # Lower temperature for more focused responses
    max_tokens=700    # Allow longer, complete responses to avoid cutoff
)

# Initialize ConversationChain
conversation = ConversationChain(
    llm=groq_chat,
    memory=conversation_memory
)

def get_pdf_text(file):
    text = ""
    pdf_reader = PyPDF2.PdfReader(file)
    for page in pdf_reader.pages:
        text += page.extract_text()
    return text

def find_doctors_by_specialization(specialization, limit=3):
    """Find doctors by specialization with intelligent matching"""
    if not specialization:
        return []
    
    # Convert to lowercase for better matching
    spec_lower = specialization.lower()
    
    # Define specialization mappings
    spec_mappings = {
        'cardiology': ['cardio', 'heart', 'cardiac'],
        'dermatology': ['derma', 'skin', 'hair'],
        'orthopedics': ['ortho', 'bone', 'joint', 'fracture'],
        'pediatrics': ['pediatric', 'child', 'kids'],
        'gynecology': ['gyne', 'women', 'obstetric'],
        'neurology': ['neuro', 'brain', 'nerve'],
        'psychiatry': ['psych', 'mental', 'depression'],
        'ophthalmology': ['eye', 'vision', 'ophthal'],
        'ent': ['ear', 'nose', 'throat', 'ent'],
        'diabetology': ['diabetes', 'diabetology'],
        'oncology': ['cancer', 'oncology'],
        'plastic surgery': ['plastic', 'cosmetic'],
        'general': ['general', 'family', 'medicine', 'multi-specialty']
    }
    
    # Find matching specializations
    matching_doctors = []
    
    for doctor in doctors_list:
        doctor_spec = doctor['specialization'].lower()
        doctor_name = doctor['name'].lower()
        
        # Direct match
        if spec_lower in doctor_spec or doctor_spec in spec_lower:
            matching_doctors.append(doctor)
        # Keyword match
        elif any(keyword in doctor_spec for keyword in spec_mappings.get(spec_lower, [spec_lower])):
            matching_doctors.append(doctor)
        # Name-based matching for specific conditions
        elif any(keyword in doctor_name for keyword in spec_mappings.get(spec_lower, [spec_lower])):
            matching_doctors.append(doctor)
    
    # Sort by rating and experience
    matching_doctors.sort(key=lambda x: (x['rating'], x['experience']), reverse=True)
    
    return matching_doctors[:limit]

def format_doctor_recommendation(doctor):
    """Format doctor information for display"""
    name = doctor['name']
    specialization = doctor['specialization']
    rating = doctor['rating']
    experience = doctor['experience']
    location = doctor['location']
    availability = doctor['availability']
    phone = doctor['phone']
    clinic = doctor['clinic']
    fee = doctor['fee']
    
    # Format rating
    rating_text = f"⭐ {rating}" if rating > 0 else "⭐ New"
    
    # Format experience
    exp_text = f"({experience} years exp)" if experience > 0 else ""
    
    # Format fee
    fee_text = f"💰 {fee}" if fee and fee != 'Contact for fees' else ""
    
    return f"👨‍⚕️ **{name}** - {specialization} {exp_text}\n📍 {location}\n🏥 {clinic}\n{rating_text} | {availability}\n📞 {phone} {fee_text}"

def extract_health_condition(user_message):
    """Extract health condition or symptoms from user message"""
    # Common health conditions and their specializations
    condition_mappings = {
        'heart': 'cardiology',
        'chest pain': 'cardiology',
        'blood pressure': 'cardiology',
        'skin': 'dermatology',
        'rash': 'dermatology',
        'acne': 'dermatology',
        'hair': 'dermatology',
        'bone': 'orthopedics',
        'joint': 'orthopedics',
        'fracture': 'orthopedics',
        'back pain': 'orthopedics',
        'child': 'pediatrics',
        'baby': 'pediatrics',
        'pregnancy': 'gynecology',
        'women': 'gynecology',
        'headache': 'neurology',
        'migraine': 'neurology',
        'depression': 'psychiatry',
        'anxiety': 'psychiatry',
        'mental': 'psychiatry',
        'eye': 'ophthalmology',
        'vision': 'ophthalmology',
        'ear': 'ent',
        'nose': 'ent',
        'throat': 'ent',
        'cough': 'general',
        'fever': 'general',
        'cold': 'general'
    }
    
    message_lower = user_message.lower()
    
    for condition, specialization in condition_mappings.items():
        if condition in message_lower:
            return specialization
    
    return 'general'

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json["message"]
    
    # Extract health condition for doctor recommendations
    health_condition = extract_health_condition(user_message)
    
    # Get relevant doctors
    recommended_doctors = find_doctors_by_specialization(health_condition, limit=2)
    
    # Create doctor recommendations text
    doctor_recommendations = ""
    if recommended_doctors:
        doctor_recommendations = "\n\n**Recommended Doctors in Aurangabad:**\n"
        for doctor in recommended_doctors:
            doctor_recommendations += format_doctor_recommendation(doctor) + "\n\n"
    
    # Context-aware prompt for concise responses
    prompt = f"""You are a helpful healthcare assistant. Provide brief, clear advice while maintaining conversation context.

**Rules:**
- Keep responses under 120 words
- Use simple language
- Be reassuring but not overly medical
- Reference previous conversation context when relevant
- If suggesting doctors, use the provided recommendations

**User Query:** {user_message}

**Available Doctor Recommendations:** {doctor_recommendations}

**Response Format:**
1. Brief advice with suggestions of medicines if applicable (1-2 sentences)
2. If applicable, mention the recommended doctors above
3. Reference previous context if relevant
4. End with: "⚠️ This is general advice. Consult a doctor for proper diagnosis."

Keep it concise, helpful, and contextually aware."""
    
    try:
        # Use conversation chain to maintain context while keeping responses concise
        response = conversation.run(prompt)
        response_text = response.strip()
        
        return jsonify({"response": response_text})
        
    except Exception as e:
        print(f"Error in chat: {e}")
        return jsonify({"response": "I'm having trouble processing your request. Please try again or consult a doctor directly."})

@app.route("/analyze", methods=["POST"])
def analyze():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    analysis_result = ""
    if file:
        if file.filename.endswith('.pdf'):
            raw_text = get_pdf_text(file)
            
            # Optimized prompt for concise medical report analysis
            analysis_prompt = f"""Analyze this medical report and provide a concise summary.

**Rules:**
- Keep summary under 200 words
- Use bullet points for key findings
- Highlight important values/results
- Suggest relevant specialist if needed

**Report Content:**
{raw_text[:2000]}  # Limit text to prevent token overflow

**Format:**
• Key Findings: [list main findings]
• Important Values: [highlight abnormal values]
• Recommendations: [brief suggestions]
• Suggested Specialist: [if applicable]

Keep it concise and actionable."""
            
            try:
                response = groq_chat.invoke(analysis_prompt)
                analysis_result = response.content
                
                # Extract potential health condition for doctor recommendations
                health_condition = extract_health_condition(raw_text)
                recommended_doctors = find_doctors_by_specialization(health_condition, limit=2)
                
                # Add doctor recommendations if relevant
                if recommended_doctors and health_condition != 'general':
                    doctor_recommendations = "\n\n**Recommended Specialists in Aurangabad:**\n"
                    for doctor in recommended_doctors:
                        doctor_recommendations += format_doctor_recommendation(doctor) + "\n"
                    analysis_result += doctor_recommendations
                
            except Exception as e:
                print(f"Error in analysis: {e}")
                analysis_result = "I was able to read your report but had trouble analyzing it. Please consult a doctor for proper interpretation."
        
        elif file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            img = Image.open(file.stream)
            analysis_result = f"📄 **Image Analysis**\n\nI received your medical image: {file.filename}\nImage size: {img.width}x{img.height} pixels\n\n⚠️ Image analysis is currently in development. Please consult a doctor for proper interpretation of medical images."

        # Store analysis in conversation memory for context
        if analysis_result:
            conversation_memory.save_context(
                {"input": f"Uploaded and analyzed: {file.filename}"},
                {"output": f"Report analysis completed. {analysis_result[:100]}..."}
            )

        return jsonify({"analysis": analysis_result})

    return jsonify({"error": "Unsupported file type"}), 400

@app.route("/search-doctors", methods=["POST"])
def search_doctors():
    """Direct doctor search endpoint"""
    try:
        data = request.json
        specialization = data.get("specialization", "").lower()
        location = data.get("location", "Aurangabad").lower()
        
        # Find doctors by specialization
        doctors = find_doctors_by_specialization(specialization, limit=10)
        
        # Filter by location if specified
        if location and location != "aurangabad":
            doctors = [doc for doc in doctors if location in doc['location'].lower() or location in doc['address'].lower()]
        
        # Format results
        results = []
        for doctor in doctors:
            results.append({
                "name": doctor['name'],
                "specialization": doctor['specialization'],
                "rating": doctor['rating'],
                "experience": doctor['experience'],
                "location": doctor['location'],
                "availability": doctor['availability'],
                "phone": doctor['phone'],
                "clinic": doctor['clinic'],
                "fee": doctor['fee']
            })
        
        return jsonify({"doctors": results})
        
    except Exception as e:
        print(f"Error in doctor search: {e}")
        return jsonify({"error": "Failed to search doctors"}), 500

@app.route("/get-specializations", methods=["GET"])
def get_specializations():
    """Get all available specializations"""
    try:
        specializations = list(set([doctor['specialization'] for doctor in doctors_list]))
        specializations.sort()
        return jsonify({"specializations": specializations})
    except Exception as e:
        print(f"Error getting specializations: {e}")
        return jsonify({"error": "Failed to get specializations"}), 500

@app.route("/get-all-doctors", methods=["GET"])
def get_all_doctors():
    """Get all doctors with pagination"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        
        paginated_doctors = doctors_list[start_idx:end_idx]
        
        return jsonify({
            "doctors": paginated_doctors,
            "total": len(doctors_list),
            "page": page,
            "per_page": per_page,
            "total_pages": (len(doctors_list) + per_page - 1) // per_page
        })
    except Exception as e:
        print(f"Error getting all doctors: {e}")
        return jsonify({"error": "Failed to get doctors"}), 500

@app.route("/clear", methods=["POST"])
def clear_chat():
    conversation_memory.clear()
    return jsonify({"status": "success"})

@app.route("/memory-status", methods=["GET"])
def memory_status():
    """Get current conversation memory status"""
    try:
        # Get memory buffer
        memory_buffer = conversation_memory.chat_memory.messages
        return jsonify({
            "total_messages": len(memory_buffer),
            "memory_window": 10,
            "status": "active"
        })
    except Exception as e:
        print(f"Error getting memory status: {e}")
        return jsonify({"error": "Failed to get memory status"}), 500

if __name__ == "__main__":
    app.run(debug=True)