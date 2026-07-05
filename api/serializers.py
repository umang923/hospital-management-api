from rest_framework import serializers
from api.models import Headquarters, SubHeadquarters, User, Visit, DoctorProfile, DailyReport
from django.contrib.auth.hashers import make_password
from django.utils.crypto import get_random_string

class HeadquartersSerializer(serializers.ModelSerializer):
    class Meta:
        model = Headquarters
        fields = ['id', 'name', 'address', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class SubHeadquartersSerializer(serializers.ModelSerializer):
    headquarters_name = serializers.ReadOnlyField(source='headquarters.name')
    headquarters = serializers.PrimaryKeyRelatedField(queryset=Headquarters.objects.all(), required=False)

    class Meta:
        model = SubHeadquarters
        fields = ['id', 'name', 'headquarters', 'headquarters_name', 'address', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove default UniqueTogetherValidator so we can validate it dynamically after injecting headquarters
        self.validators = [v for v in self.validators if not isinstance(v, serializers.UniqueTogetherValidator)]

    def validate(self, attrs):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            user = request.user
            if user.user_type == User.UserType.SUPER_ADMIN:
                if 'headquarters' not in attrs:
                    raise serializers.ValidationError({"headquarters": "This field is required for Super Admin."})
            elif user.user_type == User.UserType.HQ_ADMIN:
                # Force headquarters to be the HQ Admin's headquarters
                attrs['headquarters'] = user.headquarters
            else:
                raise serializers.ValidationError("Only Super Admins and HQ Admins can manage Sub Headquarters.")
        
        # Manual unique_together check
        name = attrs.get('name')
        headquarters = attrs.get('headquarters')
        if name and headquarters:
            qs = SubHeadquarters.objects.filter(name=name, headquarters=headquarters)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError("Sub Headquarters with this name already exists in this Headquarters.")

        return attrs


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, style={'input_type': 'password'})
    headquarters_name = serializers.ReadOnlyField(source='headquarters.name')
    sub_headquarters_name = serializers.ReadOnlyField(source='sub_headquarters.name')
    headquarters = serializers.PrimaryKeyRelatedField(queryset=Headquarters.objects.all(), required=False, allow_null=True)
    sub_headquarters = serializers.PrimaryKeyRelatedField(queryset=SubHeadquarters.objects.all(), required=False, allow_null=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'password', 'user_type', 'phone_number',
            'headquarters', 'headquarters_name', 
            'sub_headquarters', 'sub_headquarters_name',
            'first_name', 'last_name', 'is_active', 'date_joined'
        ]
        read_only_fields = ['date_joined']

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user if (request and request.user.is_authenticated) else None

        # HQ Admin creates/modifies users within their HQ only
        if user and user.user_type == User.UserType.HQ_ADMIN:
            attrs['headquarters'] = user.headquarters

        user_type = attrs.get('user_type', self.instance.user_type if self.instance else None)
        headquarters = attrs.get('headquarters', self.instance.headquarters if self.instance else None)
        sub_headquarters = attrs.get('sub_headquarters', self.instance.sub_headquarters if self.instance else None)

        if user_type == User.UserType.SUPER_ADMIN:
            attrs['headquarters'] = None
            attrs['sub_headquarters'] = None
        elif user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
            if not headquarters:
                raise serializers.ValidationError({"headquarters": "Headquarters is required for HQ Admin and HQ Staff."})
            attrs['sub_headquarters'] = None
        elif user_type == User.UserType.SUB_HQ_STAFF:
            if not sub_headquarters:
                raise serializers.ValidationError({"sub_headquarters": "Sub Headquarters is required for Sub HQ Staff."})
            attrs['headquarters'] = sub_headquarters.headquarters
        elif user_type == User.UserType.MR:
            if not headquarters and not sub_headquarters:
                raise serializers.ValidationError("Either Headquarters or Sub Headquarters is required for a Medical Representative.")
            if sub_headquarters:
                attrs['headquarters'] = sub_headquarters.headquarters

        # Enforce unique email check at validation layer
        email = attrs.get('email')
        if email:
            qs = User.objects.filter(email=email)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError({"email": "A user with this email already exists."})

        return attrs

    def create(self, validated_data):
        if 'password' in validated_data:
            validated_data['password'] = make_password(validated_data['password'])
        else:
            # Generate random password if none is provided
            validated_data['password'] = make_password(get_random_string(12))
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if 'password' in validated_data:
            instance.set_password(validated_data.pop('password'))
        return super().update(instance, validated_data)


class DoctorSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(required=False, allow_blank=True, default="")
    last_name = serializers.CharField(required=False, allow_blank=True, default="")
    specialization = serializers.CharField(source='doctor_profile.specialization')
    hospital_name = serializers.CharField(source='doctor_profile.hospital_name')
    address = serializers.CharField(source='doctor_profile.address')
    contact_number = serializers.CharField(source='phone_number', required=False, allow_blank=True, default="")
    assigned_mr = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(user_type=User.UserType.MR),
        source='doctor_profile.assigned_mr',
        required=False,
        allow_null=True
    )
    mr_name = serializers.ReadOnlyField(source='doctor_profile.assigned_mr.username')
    headquarters_name = serializers.ReadOnlyField(source='headquarters.name')
    sub_headquarters_name = serializers.ReadOnlyField(source='sub_headquarters.name')
    headquarters = serializers.PrimaryKeyRelatedField(queryset=Headquarters.objects.all(), required=False, allow_null=True)
    sub_headquarters = serializers.PrimaryKeyRelatedField(queryset=SubHeadquarters.objects.all(), required=False, allow_null=True)

    class Meta:
        model = User
        fields = [
            'id', 'first_name', 'last_name', 'specialization', 'hospital_name', 'address', 'contact_number', 'email',
            'headquarters', 'headquarters_name', 
            'sub_headquarters', 'sub_headquarters_name', 
            'assigned_mr', 'mr_name'
        ]

    def validate_assigned_mr(self, value):
        if value and value.user_type != User.UserType.MR:
            raise serializers.ValidationError("Assigned user must be a Medical Representative (MR).")
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user if (request and request.user.is_authenticated) else None

        # Name fallback to support {"name": "full name"} in JSON requests
        if request and 'name' in request.data:
            full_name = request.data.get('name', '').strip()
            if full_name:
                parts = full_name.split(' ', 1)
                attrs['first_name'] = parts[0]
                if len(parts) > 1:
                    attrs['last_name'] = parts[1]

        if user:
            if user.user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
                attrs['headquarters'] = user.headquarters
            elif user.user_type == User.UserType.SUB_HQ_STAFF:
                attrs['sub_headquarters'] = user.sub_headquarters
                attrs['headquarters'] = user.sub_headquarters.headquarters

        headquarters = attrs.get('headquarters', self.instance.headquarters if self.instance else None)
        sub_headquarters = attrs.get('sub_headquarters', self.instance.sub_headquarters if self.instance else None)

        if not headquarters and not sub_headquarters:
            raise serializers.ValidationError("Doctor must be assigned to either a Headquarters or Sub Headquarters.")

        if sub_headquarters:
            attrs['headquarters'] = sub_headquarters.headquarters

        # Enforce unique email check at validation layer
        email = attrs.get('email')
        if email:
            qs = User.objects.filter(email=email)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError({"email": "A doctor with this email already exists."})

        return attrs

    def create(self, validated_data):
        profile_data = validated_data.pop('doctor_profile', {})
        email = validated_data.get('email')
        validated_data['username'] = email  # Use email as username
        validated_data['user_type'] = User.UserType.DOCTOR
        validated_data['password'] = make_password(get_random_string(12))
        
        user = User.objects.create(**validated_data)
        DoctorProfile.objects.create(user=user, **profile_data)
        return user

    def update(self, instance, validated_data):
        profile_data = validated_data.pop('doctor_profile', {})
        
        # Update User fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update DoctorProfile fields
        profile, created = DoctorProfile.objects.get_or_create(user=instance)
        for attr, value in profile_data.items():
            setattr(profile, attr, value)
        profile.save()
        
        return instance


class VisitSerializer(serializers.ModelSerializer):
    doctor_name = serializers.ReadOnlyField(source='doctor.first_name')
    mr_name = serializers.ReadOnlyField(source='mr.username')
    mr = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(user_type=User.UserType.MR),
        required=False,
        default=None,
        allow_null=True
    )
    doctor = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(user_type=User.UserType.DOCTOR))

    class Meta:
        model = Visit
        fields = [
            'id', 'doctor', 'doctor_name', 'mr', 'mr_name', 
            'visit_date', 'purpose', 'status', 'notes', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def validate_mr(self, value):
        if value and value.user_type != User.UserType.MR:
            raise serializers.ValidationError("Assigned user must be a Medical Representative (MR).")
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user if (request and request.user.is_authenticated) else None

        if user:
            if user.user_type == User.UserType.MR:
                attrs['mr'] = user
                
                # Check that doctor is assigned to this MR
                doctor = attrs.get('doctor', self.instance.doctor if self.instance else None)
                if doctor:
                    profile = getattr(doctor, 'doctor_profile', None)
                    if not profile or profile.assigned_mr != user:
                        raise serializers.ValidationError({"doctor": "You can only schedule visits for your assigned doctors."})
            else:
                if 'mr' not in attrs and not self.instance:
                    raise serializers.ValidationError({"mr": "This field is required."})

        return attrs


class DailyReportSerializer(serializers.ModelSerializer):
    mr_name = serializers.ReadOnlyField(source='mr.username')
    mr = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(user_type=User.UserType.MR),
        required=False,
        default=None,
        allow_null=True
    )

    class Meta:
        model = DailyReport
        fields = ['id', 'mr', 'mr_name', 'report_date', 'summary', 'remarks', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user if (request and request.user.is_authenticated) else None

        if user:
            if user.user_type == User.UserType.MR:
                attrs['mr'] = user
            else:
                if 'mr' not in attrs and not self.instance:
                    raise serializers.ValidationError({"mr": "This field is required."})

        # Unique validation for mr & report_date combination
        mr = attrs.get('mr', self.instance.mr if self.instance else None)
        report_date = attrs.get('report_date', self.instance.report_date if self.instance else None)
        if mr and report_date:
            qs = DailyReport.objects.filter(mr=mr, report_date=report_date)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError("A daily report has already been submitted for this date.")

        return attrs
