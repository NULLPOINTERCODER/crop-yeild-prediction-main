import json
import re
import random
import os
from django.conf import settings
import statistics
import pickle
from .llm import generate_chat_completion

class YieldPredictor:
    def __init__(self):
        self.data = None
        self.is_loaded = False
        self.model = None
        self.load_model()
        
    def load_data(self):
        """Load and preprocess the combined_tables data"""
        if self.is_loaded and self.data:
            return self.data
            
        try:
            data_path = os.path.join(settings.BASE_DIR, 'combined_tables.txt')
            data = []
            with open(data_path, 'r') as f:
                lines = f.readlines()
                headers = lines[0].strip().split('\t')
                for line in lines[1:]:
                    values = line.strip().split('\t')
                    if len(values) == len(headers):
                        row = dict(zip(headers, values))
                        # Convert numeric fields
                        try:
                            row['yield'] = float(row['yield'])
                            row['field_area'] = float(row['field_area'])
                            row['rainfall'] = float(row['rainfall'])
                            row['year'] = int(row['year'])
                        except:
                            continue
                        data.append(row)
            self.data = data
            self.is_loaded = True
            return data
        except Exception as e:
            print(f"Error loading data: {e}")
            return []

    def load_model(self):
        """Load the trained model from pickle file"""
        model_path = os.path.join(settings.BASE_DIR, 'advisory/models/farm_model.pkl')
        try:
            from sklearn.ensemble import RandomForestRegressor
            with open(model_path, 'rb') as f:
                self.model = pickle.load(f)
            print("✓ Trained ML model loaded successfully")
        except Exception as e:
            print(f"Model not available, using rule-based prediction: {e}")
            self.model = None

    def prepare_features(self, farm_input):
        """Prepare numerical features for the model"""
        # Encode categorical variables
        crop_map = {'rice': 1, 'maize': 2, 'wheat': 3, 'groundnut': 4, 'mung': 5, 'cotton': 6, 'sugarcane': 7, 'turmeric': 8}
        district_map = {
            'angul': 1, 'balangir': 2, 'balasore': 3, 'bargarh': 4, 'bhadrak': 5, 'boudh': 6,
            'cuttack': 7, 'deogarh': 8, 'dhenkanal': 9, 'gajapati': 10, 'ganjam': 11, 'jagatsinghpur': 12,
            'jajpur': 13, 'jharsuguda': 14, 'kalahandi': 15, 'kandhamal': 16, 'kendrapara': 17, 'keonjhar': 18,
            'khordha': 19, 'koraput': 20, 'malkangiri': 21, 'mayurbhanj': 22, 'nabarangpur': 23, 'nayagarh': 24,
            'nuapada': 25, 'puri': 26, 'rayagada': 27, 'sambalpur': 28, 'sonepur': 29, 'sundargarh': 30
        }
        season_map = {'kharif': 1, 'rabi': 2, 'zaid': 3}
        irrigation_map = {'none': 0, 'drip': 1, 'tubewell': 2, 'canal': 3, 'lift': 4}
        seed_map = {'local': 0, 'hyv': 1, 'hybrid': 2}
        soil_map = {'alluvial': 1, 'red_black': 2, 'lateritic': 3, 'saline': 4}

        features = [
            crop_map.get(farm_input.crop, 0),
            district_map.get(farm_input.district, 0),
            season_map.get(farm_input.season, 0),
            irrigation_map.get(farm_input.irrigation, 0),
            seed_map.get(farm_input.seed_variety, 0),
            soil_map.get(farm_input.soil_type, 0),
            1 if farm_input.soil_health_card else 0,
            1 if farm_input.pest_presence else 0
        ]
        return features

    def predict_yield(self, farm_input):
        """Predict yield based on farm input using the trained model or rule-based fallback"""
        if self.model:
            try:
                features = self.prepare_features(farm_input)
                prediction = self.model.predict([features])[0]
                # Ensure positive prediction
                prediction = max(prediction, 100)
                # Calculate confidence interval (simplified)
                confidence_range = prediction * 0.12
                confidence = f"±{confidence_range:.0f}"
                return prediction, confidence
            except Exception as e:
                print(f"Model prediction failed: {e}, falling back to rule-based")

        # Fallback to rule-based prediction
        data = self.load_data()

        # Base yields for different crops (kg/ha)
        base_yields = {
            'rice': 3200, 'maize': 4200, 'wheat': 3500, 'groundnut': 2200,
            'mung': 1100, 'cotton': 1600, 'sugarcane': 75000, 'turmeric': 5200
        }

        base_yield = base_yields.get(farm_input.crop, 2500)

        # Apply adjustments based on farming practices
        multiplier = 1.0

        # Irrigation adjustment
        if farm_input.irrigation == 'drip':
            multiplier *= 1.25
        elif farm_input.irrigation in ['tubewell', 'canal']:
            multiplier *= 1.15
        elif farm_input.irrigation == 'lift':
            multiplier *= 1.08
        elif farm_input.irrigation == 'none':
            multiplier *= 0.85

        # Seed variety adjustment
        if farm_input.seed_variety == 'hybrid':
            multiplier *= 1.20
        elif farm_input.seed_variety == 'hyv':
            multiplier *= 1.10
        elif farm_input.seed_variety == 'local':
            multiplier *= 0.95

        # Soil type adjustment
        if farm_input.soil_type == 'alluvial':
            multiplier *= 1.05
        elif farm_input.soil_type == 'red_black':
            multiplier *= 1.02
        elif farm_input.soil_type == 'lateritic':
            multiplier *= 0.98
        elif farm_input.soil_type == 'saline':
            multiplier *= 0.85

        # Season adjustment
        if farm_input.season == 'kharif':
            multiplier *= 1.05  # Monsoon advantage
        elif farm_input.season == 'rabi':
            multiplier *= 1.10  # Better conditions
        elif farm_input.season == 'zaid':
            multiplier *= 0.95  # Summer challenges

        # Soil health card bonus
        if farm_input.soil_health_card:
            multiplier *= 1.05

        # Pest presence penalty
        if farm_input.pest_presence:
            multiplier *= 0.92

        # Calculate final prediction
        prediction = base_yield * multiplier

        # Add some randomness for realism
        variation = random.uniform(0.95, 1.05)
        prediction *= variation

        # Calculate confidence interval
        confidence_range = prediction * 0.12
        confidence = f"±{confidence_range:.0f}"

        return max(prediction, 100), confidence
    
    @staticmethod
    def _clean_ai_text(value):
        """Strip stray markdown formatting from AI-generated recommendation text."""
        text = str(value or '').strip()
        text = re.sub(r'\*\*|__', '', text)
        text = re.sub(r'^\s*#{1,6}\s*', '', text, flags=re.MULTILINE)
        return text.strip()

    @staticmethod
    def _parse_json_payload(raw_text):
        """Extract and parse a JSON object from an LLM response."""
        cleaned = (raw_text or '').strip()
        if cleaned.startswith('```'):
            cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned)
            cleaned = re.sub(r'\s*```$', '', cleaned)
        match = re.search(r'\{.*\}', cleaned, flags=re.DOTALL)
        if match:
            cleaned = match.group(0)
        return json.loads(cleaned)

    def generate_recommendations(self, farm_input, predicted_yield):
        """Generate Groq AI-powered recommendations, reasoning, and special advice from form inputs."""
        crop_name = farm_input.manual_crop if farm_input.crop == 'other' and farm_input.manual_crop else farm_input.get_crop_display()

        try:
            prompt = f"""You are a senior Indian agricultural scientist and farm advisor.
Analyze every detail of this farmer's submitted form and return a JSON object with personalized, practical, science-backed guidance.

Farmer's Form Inputs:
- State: {farm_input.state}
- District: {farm_input.district}
- Crop: {crop_name}
- Growing Season: {farm_input.get_season_display()}
- Sowing Date: {farm_input.sowing_date}
- Field Area: {farm_input.field_area} hectares
- Irrigation Type: {farm_input.get_irrigation_display()}
- Soil Type: {farm_input.get_soil_type_display()}
- Seed Variety: {farm_input.get_seed_variety_display()}
- Soil Health Card Available: {'Yes' if farm_input.soil_health_card else 'No'}
- Pest/Disease Currently Present: {'Yes' if farm_input.pest_presence else 'No'}
- Baseline Estimated Yield: {predicted_yield:.0f} kg/ha

Return ONLY a valid JSON object (no markdown fences, no `**` bold markers) with these exact keys:
{{
  "crop_suitability": "2-3 sentences auditing whether {crop_name} suits {farm_input.get_soil_type_display()} soil, {farm_input.get_season_display()} season, and {farm_input.get_irrigation_display()} irrigation in {farm_input.district}, {farm_input.state}. If poorly suited, warn clearly and suggest 2-3 better alternative crops.",
  "action_1": "High Priority Immediate Action (2-3 concrete sentences for today/sowing stage, factoring in sowing date {farm_input.sowing_date}, pest status, soil health card, and {farm_input.field_area} ha field area).",
  "action_2": "Medium Priority This-Week Action (2-3 concrete sentences covering balanced NPK/micronutrient doses or irrigation schedule tailored to {crop_name} and {farm_input.get_soil_type_display()} soil).",
  "action_3": "Standard Priority This-Month Action (2-3 concrete sentences covering crop growth stage care, weed/pest monitoring, or moisture conservation for this month).",
  "reasoning": "3-4 sentences explaining how the yield estimate ({predicted_yield:.0f} kg/ha), climate/soil conditions in {farm_input.district}, {farm_input.state}, {farm_input.get_irrigation_display()} irrigation, {farm_input.get_seed_variety_display()} seeds, and pest/soil health card inputs shaped this advisory.",
  "special_advice": "2-3 sentences giving one high-impact, region-specific expert tip tailored specifically to {crop_name} farmers in {farm_input.district}, {farm_input.state}.",
  "estimated_gain": 12.0
}}

Rules:
- Every text field must be clean plain text (no `**`, no markdown headings, no bullet symbols).
- `action_1`, `action_2`, and `action_3` must be distinct, concrete, and directly tied to the form inputs.
- `estimated_gain` must be a single number (e.g. 12.5) representing realistic percentage yield improvement (between 2 and 35)."""

            ai_response = generate_chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise Indian agricultural scientist. Always respond with a single valid JSON object containing plain-text values tailored to the farmer's exact inputs."
                    },
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1600,
                temperature=0.4,
                response_format={"type": "json_object"},
            )
            print(f"DEBUG AI Response:\n{ai_response}")

            data = self._parse_json_payload(ai_response)

            action_1 = self._clean_ai_text(data.get('action_1')) or self._get_priority_action_1(farm_input)
            action_2 = self._clean_ai_text(data.get('action_2')) or self._get_priority_action_2(farm_input)
            action_3 = self._clean_ai_text(data.get('action_3')) or self._get_priority_action_3(farm_input)
            reasoning = self._clean_ai_text(data.get('reasoning'))
            crop_suitability = self._clean_ai_text(data.get('crop_suitability'))
            special_advice = self._clean_ai_text(data.get('special_advice'))

            if not reasoning:
                reasoning = self._get_reasoning(farm_input)
            if not crop_suitability:
                crop_suitability = self._get_crop_suitability(farm_input)
            if not special_advice:
                special_advice = self._get_special_advice(farm_input)

            raw_gain = data.get('estimated_gain')
            try:
                estimated_gain = float(raw_gain)
                estimated_gain = max(1.0, min(45.0, estimated_gain))
            except (TypeError, ValueError):
                estimated_gain = self._calculate_potential_gain(farm_input)

            return {
                'action_1': action_1,
                'action_2': action_2,
                'action_3': action_3,
                'reasoning': reasoning,
                'estimated_gain': round(estimated_gain, 1),
                'crop_suitability': crop_suitability,
                'special_advice': special_advice,
            }

        except Exception as e:
            print(f"CRITICAL AI ERROR: {e}")
            return {
                'action_1': self._get_priority_action_1(farm_input),
                'action_2': self._get_priority_action_2(farm_input),
                'action_3': self._get_priority_action_3(farm_input),
                'reasoning': self._get_reasoning(farm_input),
                'estimated_gain': self._calculate_potential_gain(farm_input),
                'crop_suitability': self._get_crop_suitability(farm_input),
                'special_advice': self._get_special_advice(farm_input)
            }

    def _calculate_potential_gain(self, farm_input):
        """Calculate potential yield gain from improved practices"""
        gain = 0
        
        # Irrigation improvement potential
        if farm_input.irrigation == 'none':
            gain += 20
        elif farm_input.irrigation in ['lift', 'canal']:
            gain += 8
        elif farm_input.irrigation == 'tubewell':
            gain += 5
        
        # Seed variety improvement
        if farm_input.seed_variety == 'local':
            gain += 15
        elif farm_input.seed_variety == 'hyv':
            gain += 8
        
        # Soil health improvement
        if not farm_input.soil_health_card:
            gain += 10
        
        # Pest management
        if farm_input.pest_presence:
            gain += 12
        
        # Cap the gain between 5-25%
        return min(max(gain, 5), 25)
    
    def _get_priority_action_1(self, farm_input):
        """Get highest priority immediate action"""
        if farm_input.irrigation == 'none' and farm_input.crop in ['rice', 'sugarcane']:
            return "URGENT: Install irrigation system immediately - these crops need consistent water supply for survival and yield"
        elif farm_input.pest_presence:
            return "IMMEDIATE: Apply integrated pest management - spray neem oil and set up pheromone traps within 2 days"
        elif not farm_input.soil_health_card:
            return "HIGH PRIORITY: Get soil health card from nearest agriculture office to optimize fertilizer application"
        elif farm_input.irrigation == 'none':
            return "CRITICAL: Install drip irrigation system to increase water efficiency and boost yield by 20-25%"
        else:
            return "OPTIMIZE: Monitor soil moisture daily and apply irrigation at critical crop growth stages"
    
    def _get_priority_action_2(self, farm_input):
        """Get second priority action"""
        if farm_input.soil_health_card:
            crop_fertilizer = {
                'rice': "Apply 120:60:40 NPK kg/ha in 3 splits - 50% basal, 25% tillering, 25% panicle stage",
                'maize': "Apply 150:75:40 NPK kg/ha - 1/3 at sowing, 1/3 at knee-high, 1/3 at tasseling",
                'wheat': "Apply 120:60:40 NPK kg/ha in 3 splits based on soil test recommendations",
                'groundnut': "Apply 20:60:40 NPK kg/ha - groundnut fixes nitrogen naturally",
                'cotton': "Apply 150:75:75 NPK kg/ha in splits with micronutrients",
                'sugarcane': "Apply 300:150:150 NPK kg/ha in 4 splits throughout growing season"
            }
            return crop_fertilizer.get(farm_input.crop, "Apply balanced NPK fertilizer as per soil test in 2-3 splits")
        else:
            return "Apply balanced NPK fertilizer (consult agriculture officer) and get soil testing done immediately"
    
    def _get_priority_action_3(self, farm_input):
        """Get third priority action"""
        if farm_input.seed_variety == 'local':
            return f"UPGRADE: Switch to hybrid or HYV {farm_input.crop} varieties for 15-20% higher yield next season"
        elif farm_input.season == 'kharif':
            return "WEATHER PREP: Monitor weather forecasts and provide drainage during heavy rains to prevent waterlogging"
        elif farm_input.season == 'rabi':
            return "TIMING: Ensure timely sowing and harvest to avoid heat stress and maximize market prices"
        else:
            return "FIELD MANAGEMENT: Maintain proper plant spacing, weed control, and regular field monitoring for diseases"

    def _get_reasoning(self, farm_input):
        """Fallback reasoning summary if AI API is unavailable"""
        crop_name = farm_input.manual_crop if farm_input.crop == 'other' and farm_input.manual_crop else farm_input.get_crop_display()
        return (
            f"Analysis for {crop_name} ({farm_input.get_seed_variety_display()}) in {farm_input.district}, {farm_input.state} "
            f"during {farm_input.get_season_display()} season on {farm_input.get_soil_type_display()} soil "
            f"with {farm_input.get_irrigation_display()} irrigation across {farm_input.field_area} ha."
        )

    def _get_special_advice(self, farm_input):
        """Get special advice for the farm"""
        return f"For {farm_input.get_crop_display()} in {farm_input.get_season_display()} season, ensure timely operations and monitor weather conditions regularly."
    
    def _get_crop_suitability(self, farm_input):
        """Analyze crop suitability and suggest alternatives if needed"""
        unsuitable_combinations = {
            ('rice', 'saline'): "Rice struggles in saline soil. Consider: Barley, Mustard, or Salt-tolerant rice varieties.",
            ('wheat', 'lateritic'): "Wheat is not ideal for lateritic soil. Better options: Millets, Pulses, or Groundnut.",
            ('sugarcane', 'none'): "Sugarcane needs irrigation. Without it, grow: Millets, Pulses, or Groundnut instead.",
            ('rice', 'zaid'): "Rice in summer (Zaid) is challenging. Consider: Mung, Watermelon, or Cucumber.",
        }
        
        key = (farm_input.crop, farm_input.soil_type)
        if key in unsuitable_combinations:
            return unsuitable_combinations[key]
        
        key = (farm_input.crop, farm_input.irrigation)
        if key in unsuitable_combinations:
            return unsuitable_combinations[key]
        
        key = (farm_input.crop, farm_input.season)
        if key in unsuitable_combinations:
            return unsuitable_combinations[key]
        
        return f"{farm_input.get_crop_display()} is suitable for your {farm_input.get_soil_type_display()} soil in {farm_input.get_season_display()} season with {farm_input.get_irrigation_display()} irrigation."

    def get_district_average(self, district, crop, season):
        """Get average yield for district, crop, season combination"""
        # District and crop specific averages (simplified)
        district_crop_avg = {
            'rice': 2800, 'maize': 3500, 'wheat': 3000, 'groundnut': 1900,
            'mung': 950, 'cotton': 1400, 'sugarcane': 68000, 'turmeric': 4500
        }
        
        base_avg = district_crop_avg.get(crop, 2200)
        
        # Season adjustment
        if season == 'kharif':
            base_avg *= 0.95
        elif season == 'rabi':
            base_avg *= 1.05
        elif season == 'zaid':
            base_avg *= 0.90
        
        return base_avg

# Global instance
yield_predictor = YieldPredictor()