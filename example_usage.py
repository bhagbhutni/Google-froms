"""
Example usage of the Google Forms Bot
"""

from google_forms_bot import GoogleFormsBot
import json

def example_with_json_file():
    """
    Example using a JSON file for answers
    """
    bot = GoogleFormsBot(headless=True)
    
    try:
        # Fill a form using a JSON file
        success = bot.fill_form(
            form_url="https://docs.google.com/forms/d/e/YOUR_FORM_URL/viewform",
            answers_file="sample_answers.json"
        )
        
        if success:
            print("Form filled successfully using JSON file!")
        else:
            print("Failed to fill the form using JSON file.")
    finally:
        bot.close()

def example_with_dictionary():
    """
    Example using a dictionary for answers
    """
    bot = GoogleFormsBot(headless=True)
    
    # Define answers as a dictionary
    answers = {
        "What is your name?": "John Doe",
        "What is your email address?": "johndoe@example.com",
        "How would you rate our service?": "Excellent",
        "Which features do you use most?": ["Email", "Calendar"],
        "Comments": "This is a great product!"
    }
    
    try:
        # Fill a form using the dictionary
        success = bot.fill_form(
            form_url="https://docs.google.com/forms/d/e/YOUR_FORM_URL/viewform",
            answers_dict=answers
        )
        
        if success:
            print("Form filled successfully using dictionary!")
        else:
            print("Failed to fill the form using dictionary.")
    finally:
        bot.close()

def create_custom_answers_file():
    """
    Create a custom answers file
    """
    custom_answers = {
        "Name": "Jane Smith",
        "Email": "jane@example.com",
        "Age": "30",
        "Occupation": "Software Engineer",
        "How satisfied are you?": "Very Satisfied",
        "Would you recommend us?": "Yes",
        "Additional comments": "Great service overall!"
    }
    
    with open("custom_answers.json", "w") as f:
        json.dump(custom_answers, f, indent=2)
    
    print("Custom answers file created: custom_answers.json")

if __name__ == "__main__":
    print("Creating custom answers file...")
    create_custom_answers_file()
    
    print("\nTo use the bot, replace 'YOUR_FORM_URL' in the examples with an actual Google Form URL")
    print("Then uncomment the example you want to run:")
    print("# example_with_json_file()")
    print("# example_with_dictionary()")