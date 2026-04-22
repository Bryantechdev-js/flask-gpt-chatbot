from django import forms
from .models import ChatRule


class ChatRuleForm(forms.ModelForm):
    class Meta:
        model = ChatRule
        fields = ['keyword', 'response', 'category', 'is_active']
