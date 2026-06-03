from rest_framework import serializers
from .models import Employee, Allowance, Event


class AllowanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Allowance
        fields = ("id", "employee", "name", "amount", "taxable")
        extra_kwargs = {"employee": {"required": False}}


class EventSerializer(serializers.ModelSerializer):
    worker_count = serializers.IntegerField(source="workers.count", read_only=True)

    class Meta:
        model = Event
        fields = ("id", "name", "location", "start_date", "end_date", "notes", "worker_count")


class EmployeeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    allowances = AllowanceSerializer(many=True, read_only=True)
    assigned_event_name = serializers.CharField(source="assigned_event.name", read_only=True, default="")

    class Meta:
        model = Employee
        fields = (
            "id", "employee_number", "employee_type", "first_name", "last_name", "full_name",
            "national_id", "phone_number", "email", "kra_pin", "nssf_number", "shif_number",
            "position", "monthly_salary", "daily_rate", "bank_name", "bank_account",
            "employment_date", "employment_status", "assigned_event", "assigned_event_name",
            "allowances", "created_at",
        )
        read_only_fields = ("id", "created_at")

    def validate(self, attrs):
        etype = attrs.get("employee_type", getattr(self.instance, "employee_type", Employee.Type.PERMANENT))
        if etype == Employee.Type.PERMANENT:
            salary = attrs.get("monthly_salary", getattr(self.instance, "monthly_salary", 0))
            if not salary or salary <= 0:
                raise serializers.ValidationError({"monthly_salary": "Permanent employees require a monthly salary."})
        else:
            rate = attrs.get("daily_rate", getattr(self.instance, "daily_rate", 0))
            if not rate or rate <= 0:
                raise serializers.ValidationError({"daily_rate": "Casual workers require a daily rate."})
        return attrs
