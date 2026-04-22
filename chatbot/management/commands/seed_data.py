from django.core.management.base import BaseCommand
from chatbot.models import ChatRule, WelcomeMessage, FallbackResponse


class Command(BaseCommand):
    help = 'Seed the database with initial chatbot rules and messages'

    def handle(self, *args, **kwargs):
        WelcomeMessage.objects.get_or_create(
            message='Welcome to TTSET GLOBAL LTD. How can I help you today?'
        )

        FallbackResponse.objects.get_or_create(
            message='Sorry, I do not understand your question yet. Please contact TTSET GLOBAL LTD directly.'
        )

        rules = [
            ('services',  'TTSET GLOBAL LTD offers software development, data analytics, cybersecurity, digital marketing, and professional training.', 'General'),
            ('training',  'TTSET GLOBAL LTD offers practical training in data analytics, web development, cybersecurity, and related fields.', 'Training'),
            ('location',  'TTSET GLOBAL LTD is located in Douala, Cameroon.', 'General'),
            ('located',   'TTSET GLOBAL LTD is located in Douala, Cameroon.', 'General'),
            ('where',     'TTSET GLOBAL LTD is located in Douala, Cameroon.', 'General'),
            ('contact',   'You can contact TTSET GLOBAL LTD through phone, WhatsApp, or email.', 'General'),
            ('reach',     'You can contact TTSET GLOBAL LTD through phone, WhatsApp, or email.', 'General'),
            ('about',     'TTSET GLOBAL LTD is a technology company delivering innovative digital solutions across Africa and beyond.', 'General'),
            ('hello',     'Hello! Welcome to TTSET GLOBAL LTD. How can I assist you today?', 'Greeting'),
            ('hi',        'Hi there! I am the TTSET Assistant. Ask me anything about our services or company.', 'Greeting'),
            ('hey',       'Hey! Great to see you. How can I help you today?', 'Greeting'),
            ('price',     'Please contact TTSET GLOBAL LTD directly for pricing information tailored to your needs.', 'Sales'),
            ('cost',      'Please contact TTSET GLOBAL LTD directly for pricing information tailored to your needs.', 'Sales'),
            ('website',   'Visit our website or contact us for more information about TTSET GLOBAL LTD.', 'General'),
            ('help',      'I can help you with information about our services, training programs, location, pricing, and contact details. Just ask!', 'General'),
            ('ttset',     'TTSET GLOBAL LTD is a technology company delivering innovative digital solutions across Africa and beyond.', 'General'),
        ]

        created = 0
        for keyword, response, category in rules:
            _, was_created = ChatRule.objects.get_or_create(
                keyword=keyword,
                defaults={'response': response, 'category': category}
            )
            if was_created:
                created += 1

        self.stdout.write(self.style.SUCCESS(
            f'Seed complete. {created} new rule(s) added.'
        ))
