from flask import Flask, request, jsonify, send_from_directory
import anthropic
import requests
import re
import json
import base64
import os
import pickle
from datetime import date
from bs4 import BeautifulSoup
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build