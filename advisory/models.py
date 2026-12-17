from django.db import models
from django.contrib.auth.models import User

class FarmInput(models.Model):
    CROP_CHOICES = [
        ('rice', 'Rice'), ('maize', 'Maize'), ('wheat', 'Wheat'),
        ('groundnut', 'Groundnut'), ('mung', 'Mung'), ('cotton', 'Cotton'),
        ('sugarcane', 'Sugarcane'), ('turmeric', 'Turmeric'), ('other', 'Other')
    ]
    
    SEASON_CHOICES = [
        ('kharif', 'Kharif'), ('rabi', 'Rabi'), ('zaid', 'Zaid')
    ]
    
    IRRIGATION_CHOICES = [
        ('none', 'None/Rainfed'), ('tubewell', 'Tube well'),
        ('canal', 'Canal'), ('lift', 'Lift'), ('drip', 'Drip')
    ]
    
    SOIL_CHOICES = [
        ('alluvial', 'Alluvial'), ('lateritic', 'Lateritic'),
        ('red_black', 'Red & Black'), ('saline', 'Saline')
    ]
    
    SEED_CHOICES = [
        ('local', 'Local'), ('hyv', 'HYV'), ('hybrid', 'Hybrid')
    ]
    
    state = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    crop = models.CharField(max_length=50, choices=CROP_CHOICES)
    manual_crop = models.CharField(max_length=100, blank=True, null=True)
    season = models.CharField(max_length=20, choices=SEASON_CHOICES)
    sowing_date = models.DateField()
    field_area = models.FloatField(help_text="Area in hectares")
    irrigation = models.CharField(max_length=20, choices=IRRIGATION_CHOICES)
    soil_type = models.CharField(max_length=20, choices=SOIL_CHOICES)
    soil_health_card = models.BooleanField(default=False)
    seed_variety = models.CharField(max_length=20, choices=SEED_CHOICES)
    pest_presence = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.crop} - {self.district} - {self.season}"

class Recommendation(models.Model):
    farm_input = models.OneToOneField(FarmInput, on_delete=models.CASCADE)
    predicted_yield = models.FloatField()
    confidence_interval = models.CharField(max_length=50)
    estimated_gain = models.FloatField()
    action_1 = models.TextField()
    action_2 = models.TextField()
    action_3 = models.TextField()
    reasoning = models.TextField()
    crop_suitability = models.TextField(blank=True, null=True)
    special_advice = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Recommendation for {self.farm_input}"

class Contact(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Contact from {self.name}: {self.subject}"

class PesticideShop(models.Model):
    shop_name = models.CharField(max_length=200)
    owner_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    state = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    address = models.TextField()
    pincode = models.CharField(max_length=10)
    pesticides_available = models.TextField(help_text="List of pesticides available (comma-separated)")
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.shop_name} - {self.district}"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    state = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    village = models.CharField(max_length=120, blank=True)
    farm_size_hectares = models.FloatField(blank=True, null=True)
    primary_crop = models.CharField(max_length=50, choices=FarmInput.CROP_CHOICES, blank=True)
    soil_type = models.CharField(max_length=20, choices=FarmInput.SOIL_CHOICES, blank=True)
    irrigation = models.CharField(max_length=20, choices=FarmInput.IRRIGATION_CHOICES, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    PROFILE_CHECK_FIELDS = [
        ('full_name', 'Full Name'),
        ('email', 'Email Address'),
        ('phone', 'Phone Number'),
        ('state', 'State'),
        ('district', 'District'),
        ('farm_size_hectares', 'Farm Size (hectares)'),
        ('primary_crop', 'Primary Crop'),
        ('soil_type', 'Soil Type'),
        ('irrigation', 'Irrigation Type'),
    ]

    def __str__(self):
        return f"Profile of {self.user.username}"

    def get_missing_fields(self):
        """Return list of human-readable labels for incomplete profile fields."""
        missing = []
        for field_name, label in self.PROFILE_CHECK_FIELDS:
            value = self.user.email if field_name == 'email' else getattr(self, field_name)
            if value is None or (isinstance(value, str) and not value.strip()):
                missing.append(label)
        return missing

    @property
    def completion_percentage(self):
        total = len(self.PROFILE_CHECK_FIELDS)
        completed = total - len(self.get_missing_fields())
        return round((completed / total) * 100) if total else 100

    @property
    def is_complete(self):
        return len(self.get_missing_fields()) == 0
