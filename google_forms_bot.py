"""
Google Forms Auto-Filler Bot

This script automatically fills out Google Forms by reading questions and providing answers
based on a predefined mapping of questions to answers.
"""

import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import json
import logging

class GoogleFormsBot:
    def __init__(self, driver_path=None, headless=False):
        """
        Initialize the Google Forms Bot
        
        Args:
            driver_path (str): Path to the ChromeDriver executable
            headless (bool): Whether to run the browser in headless mode
        """
        self.driver = None
        self.answers = {}
        self.setup_driver(headless)
        self.setup_logging()
    
    def setup_driver(self, headless=False):
        """Setup the Chrome WebDriver with appropriate options"""
        from selenium.webdriver.chrome.options import Options
        
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('google_forms_bot.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def load_answers(self, answers_file):
        """
        Load answers from a JSON file
        
        Args:
            answers_file (str): Path to the JSON file containing question-answer mappings
        """
        try:
            with open(answers_file, 'r', encoding='utf-8') as f:
                self.answers = json.load(f)
            self.logger.info(f"Loaded answers from {answers_file}")
        except FileNotFoundError:
            self.logger.error(f"Answers file {answers_file} not found")
            raise
        except json.JSONDecodeError:
            self.logger.error(f"Invalid JSON in {answers_file}")
            raise
    
    def find_questions(self):
        """
        Find all questions on the current form page
        
        Returns:
            list: List of question elements
        """
        # Wait for the form to load
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "freebirdFormviewerComponentsQuestionBaseRoot"))
            )
        except TimeoutException:
            self.logger.warning("Form elements not found, trying alternative selectors")
            # Try other common selectors for Google Forms
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "form"))
                )
            except TimeoutException:
                self.logger.error("Could not find form elements")
                return []
        
        # Find question containers
        questions = self.driver.find_elements(By.CLASS_NAME, "freebirdFormviewerComponentsQuestionBaseRoot")
        
        # If the above doesn't work, try alternative selectors
        if not questions:
            question_selectors = [
                "//*[@class='freebirdFormviewerComponentsQuestionBaseTitle exportTitle' or contains(@class, 'quantumWizTextinputPaperinputInput')]",
                "//div[contains(@class, 'freebirdFormviewerComponentsQuestion')]",
                "//div[contains(@class, 'appsMaterialWizToggleEl') or contains(@class, 'freebirdFormviewerComponentsQuestion')]"
            ]
            
            for selector in question_selectors:
                try:
                    questions = self.driver.find_elements(By.XPATH, selector)
                    if questions:
                        break
                except:
                    continue
        
        self.logger.info(f"Found {len(questions)} questions on the page")
        return questions
    
    def get_question_text(self, question_element):
        """
        Extract the question text from a question element
        
        Args:
            question_element: Selenium element representing a question
            
        Returns:
            str: The text of the question
        """
        # Try different selectors to get the question text
        selectors = [
            ".//span[@class='freebirdFormviewerComponentsQuestionBaseTitle exportTitle']",
            ".//div[@class='freebirdFormviewerComponentsQuestionBaseTitle exportTitle']",
            ".//label",
            ".//legend",
            ".//*[contains(@class, 'exportTitle')]",
            "."
        ]
        
        for selector in selectors:
            try:
                text_element = question_element.find_element(By.XPATH, selector)
                text = text_element.text.strip()
                if text:
                    return text
            except NoSuchElementException:
                continue
        
        return "Unknown Question"
    
    def fill_text_field(self, question_element, answer):
        """
        Fill a text field question
        
        Args:
            question_element: The question element
            answer (str): The answer to fill
        """
        try:
            # Look for text input fields
            text_inputs = question_element.find_elements(By.XPATH, ".//input[@type='text' or @type='email' or @type='number']")
            text_inputs.extend(question_element.find_elements(By.XPATH, ".//textarea"))
            
            if text_inputs:
                text_inputs[0].clear()
                text_inputs[0].send_keys(answer)
                self.logger.info(f"Filled text field with: {answer}")
                return True
        except Exception as e:
            self.logger.warning(f"Could not fill text field: {e}")
        
        return False
    
    def fill_checkbox_field(self, question_element, answer):
        """
        Fill a checkbox question
        
        Args:
            question_element: The question element
            answer (str or list): The answer(s) to select
        """
        try:
            # Convert answer to list if it's a string
            if isinstance(answer, str):
                answers = [answer]
            else:
                answers = answer
            
            # Find all checkboxes in the question
            checkboxes = question_element.find_elements(By.XPATH, ".//input[@type='checkbox']")
            
            # For each answer, find and click the corresponding checkbox
            for answer_text in answers:
                for checkbox in checkboxes:
                    try:
                        label = checkbox.find_element(By.XPATH, "./following-sibling::*[1]")
                        if answer_text.lower() in label.text.lower():
                            if not checkbox.is_selected():
                                checkbox.click()
                            self.logger.info(f"Selected checkbox: {answer_text}")
                            break
                    except:
                        # Try alternative way to find the label
                        try:
                            parent = checkbox.find_element(By.XPATH, "./..")
                            label = parent.find_element(By.XPATH, ".//div[contains(@class, 'exportLabel') or contains(@class, 'appsMaterialWizToggleLabeledText')]")
                            if answer_text.lower() in label.text.lower():
                                if not checkbox.is_selected():
                                    checkbox.click()
                                self.logger.info(f"Selected checkbox: {answer_text}")
                                break
                        except:
                            continue
            return True
        except Exception as e:
            self.logger.warning(f"Could not fill checkbox field: {e}")
        
        return False
    
    def fill_radio_field(self, question_element, answer):
        """
        Fill a radio button question
        
        Args:
            question_element: The question element
            answer (str): The answer to select
        """
        try:
            # Find all radio buttons in the question
            radios = question_element.find_elements(By.XPATH, ".//input[@type='radio']")
            
            # For each radio button, check if its label matches the answer
            for radio in radios:
                try:
                    label = radio.find_element(By.XPATH, "./following-sibling::*[1]")
                    if answer.lower() in label.text.lower():
                        if not radio.is_selected():
                            radio.click()
                        self.logger.info(f"Selected radio button: {answer}")
                        return True
                except:
                    # Try alternative way to find the label
                    try:
                        parent = radio.find_element(By.XPATH, "./..")
                        label = parent.find_element(By.XPATH, ".//div[contains(@class, 'exportLabel') or contains(@class, 'appsMaterialWizToggleLabeledText')]")
                        if answer.lower() in label.text.lower():
                            if not radio.is_selected():
                                radio.click()
                            self.logger.info(f"Selected radio button: {answer}")
                            return True
                    except:
                        continue
        except Exception as e:
            self.logger.warning(f"Could not fill radio field: {e}")
        
        return False
    
    def fill_dropdown_field(self, question_element, answer):
        """
        Fill a dropdown question
        
        Args:
            question_element: The question element
            answer (str): The answer to select
        """
        try:
            # Find the select element
            select_element = question_element.find_element(By.XPATH, ".//select")
            select = Select(select_element)
            
            # Try to select by visible text
            try:
                select.select_by_visible_text(answer)
                self.logger.info(f"Selected dropdown option: {answer}")
                return True
            except:
                # Try to select by value
                try:
                    select.select_by_value(answer)
                    self.logger.info(f"Selected dropdown option: {answer}")
                    return True
                except:
                    # Try to select by index
                    try:
                        options = select.options
                        for i, option in enumerate(options):
                            if answer.lower() in option.text.lower():
                                select.select_by_index(i)
                                self.logger.info(f"Selected dropdown option: {answer}")
                                return True
                    except:
                        pass
        except Exception as e:
            self.logger.warning(f"Could not fill dropdown field: {e}")
        
        return False
    
    def fill_question(self, question_element, question_text, answer):
        """
        Fill a question based on its type and the provided answer
        
        Args:
            question_element: The question element
            question_text (str): The text of the question
            answer: The answer to fill
        """
        self.logger.info(f"Processing question: {question_text}")
        
        # Determine the type of question and fill accordingly
        # Check for different input types within the question element
        if isinstance(answer, list):
            # Handle multiple answers (like for checkboxes)
            return self.fill_checkbox_field(question_element, answer)
        else:
            # Check for text field
            text_inputs = question_element.find_elements(By.XPATH, ".//input[@type='text' or @type='email' or @type='number']")
            text_inputs.extend(question_element.find_elements(By.XPATH, ".//textarea"))
            if text_inputs:
                return self.fill_text_field(question_element, answer)
            
            # Check for radio buttons
            radios = question_element.find_elements(By.XPATH, ".//input[@type='radio']")
            if radios:
                return self.fill_radio_field(question_element, answer)
            
            # Check for checkboxes
            checkboxes = question_element.find_elements(By.XPATH, ".//input[@type='checkbox']")
            if checkboxes:
                return self.fill_checkbox_field(question_element, answer)
            
            # Check for dropdown
            dropdowns = question_element.find_elements(By.XPATH, ".//select")
            if dropdowns:
                return self.fill_dropdown_field(question_element, answer)
        
        self.logger.warning(f"Could not identify question type for: {question_text}")
        return False
    
    def submit_form(self):
        """
        Submit the Google Form
        """
        try:
            # Look for the submit button
            submit_buttons = self.driver.find_elements(By.XPATH, "//span[contains(text(), 'Submit') or contains(text(), 'submit') or contains(@class, 'appsMaterialWizButtonPaperbuttonLabel')]")
            
            if not submit_buttons:
                # Try alternative selectors for submit button
                submit_buttons = self.driver.find_elements(By.XPATH, "//div[contains(@role, 'button') and contains(text(), 'Submit')]")
            
            if submit_buttons:
                submit_button = submit_buttons[0]
                
                # Scroll to the button if needed
                self.driver.execute_script("arguments[0].scrollIntoView();", submit_button)
                
                # Wait a bit for any animations to complete
                time.sleep(1)
                
                # Click the submit button
                submit_button.click()
                
                self.logger.info("Form submitted successfully")
                
                # Wait for confirmation page
                try:
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'Thanks') or contains(text(), 'thank')]"))
                    )
                    self.logger.info("Form submission confirmed")
                except TimeoutException:
                    self.logger.warning("Could not confirm form submission")
                
                return True
            else:
                self.logger.error("Could not find submit button")
                return False
        except Exception as e:
            self.logger.error(f"Error submitting form: {e}")
            return False
    
    def fill_form(self, form_url, answers_file=None, answers_dict=None):
        """
        Fill out a Google Form
        
        Args:
            form_url (str): URL of the Google Form to fill
            answers_file (str): Path to JSON file with answers
            answers_dict (dict): Dictionary with answers (alternative to file)
        """
        # Load answers if provided
        if answers_file:
            self.load_answers(answers_file)
        elif answers_dict:
            self.answers = answers_dict
        else:
            self.logger.error("Either answers_file or answers_dict must be provided")
            return False
        
        try:
            # Navigate to the form
            self.logger.info(f"Navigating to form: {form_url}")
            self.driver.get(form_url)
            
            # Wait for the page to load
            time.sleep(3)
            
            # Process each page of the form (in case of multi-page forms)
            page = 1
            while True:
                self.logger.info(f"Processing page {page} of the form")
                
                # Find all questions on the current page
                questions = self.find_questions()
                
                if not questions:
                    self.logger.warning("No questions found on this page")
                    break
                
                # Process each question
                for question_element in questions:
                    question_text = self.get_question_text(question_element)
                    self.logger.info(f"Found question: {question_text}")
                    
                    # Look for an answer in our answers dictionary
                    matched_answer = None
                    for key, value in self.answers.items():
                        if key.lower() in question_text.lower() or question_text.lower() in key.lower():
                            matched_answer = value
                            self.logger.info(f"Matched question '{question_text}' with answer '{value}'")
                            break
                    
                    # If no specific answer found, try to use a default answer if available
                    if matched_answer is None:
                        if "default" in self.answers:
                            matched_answer = self.answers["default"]
                            self.logger.info(f"Using default answer for question: {question_text}")
                    
                    # Fill the question if we have an answer
                    if matched_answer is not None:
                        self.fill_question(question_element, question_text, matched_answer)
                    else:
                        self.logger.warning(f"No answer found for question: {question_text}")
                
                # Check if there's a next page button
                try:
                    next_buttons = self.driver.find_elements(By.XPATH, "//span[contains(text(), 'Next') or contains(text(), 'next')]")
                    if next_buttons and page == 1:  # Only click next if we're on the first page
                        next_button = next_buttons[0]
                        self.driver.execute_script("arguments[0].scrollIntoView();", next_button)
                        time.sleep(1)
                        next_button.click()
                        time.sleep(2)  # Wait for the next page to load
                        page += 1
                    else:
                        break  # No more pages
                except:
                    break  # No next button found, assume end of form
            
            # Submit the form
            self.submit_form()
            
            return True
        except Exception as e:
            self.logger.error(f"Error filling form: {e}")
            return False
    
    def close(self):
        """Close the browser"""
        if self.driver:
            self.driver.quit()
            self.logger.info("Browser closed")


def main():
    """Main function to demonstrate the Google Forms Bot"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Google Forms Auto-Filler Bot")
    parser.add_argument("form_url", help="URL of the Google Form to fill")
    parser.add_argument("answers_file", help="Path to JSON file containing question-answer mappings")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    
    args = parser.parse_args()
    
    # Create the bot
    bot = GoogleFormsBot(headless=args.headless)
    
    try:
        # Fill the form
        success = bot.fill_form(args.form_url, args.answers_file)
        
        if success:
            print("Form filled successfully!")
        else:
            print("Failed to fill the form.")
    finally:
        # Always close the browser
        bot.close()


if __name__ == "__main__":
    main()