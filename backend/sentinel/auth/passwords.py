from django.core.exceptions import ValidationError


class PasswordCharactersValidator:
    """Requires a capital letter and a special character, in any alphabet."""

    message = "The password must contain a capital letter and a special character."

    def validate(self, password, user=None):
        has_capital = any(character.isupper() for character in password)
        has_special = any(not character.isalnum() and not character.isspace() for character in password)
        if not (has_capital and has_special):
            raise ValidationError(self.message, code="password_characters_missing")

    def get_help_text(self):
        return self.message
