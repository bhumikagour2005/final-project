import requests
import streamlit as st
from typing import Dict, Any, Optional, Union, List

BASE_URL = "http://localhost:8000/api/v1"

class APIClient:
    @staticmethod
    def get_headers() -> Dict[str, str]:
        headers = {}
        # Fetch JWT token from Streamlit Session State if user is authenticated
        if "jwt_token" in st.session_state and st.session_state.jwt_token:
            headers["Authorization"] = f"Bearer {st.session_state.jwt_token}"
        return headers

    @classmethod
    def request(
        cls, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict[str, Any]] = None, 
        params: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        timeout: int = 30
    ) -> Union[Dict[str, Any], List[Any]]:
        url = f"{BASE_URL}/{endpoint.lstrip('/')}"
        headers = cls.get_headers()
        
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=headers, params=params, timeout=timeout)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=headers, params=params, timeout=timeout)
            elif method.upper() == "POST":
                if files:
                    # In files request, requests manages the headers automatically
                    file_headers = headers.copy()
                    response = requests.post(url, headers=file_headers, files=files, params=params, timeout=timeout)
                else:
                    response = requests.post(url, headers=headers, json=data, params=params, timeout=timeout)
            else:
                raise ValueError(f"Unsupported request method: {method}")

            # Raise for HTTP error codes
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.HTTPError as he:
            err_detail = "HTTP Error occurred"
            try:
                err_detail = response.json().get("detail", err_detail)
            except Exception:
                err_detail = response.text or err_detail
            raise Exception(err_detail)
        except requests.exceptions.Timeout:
            raise Exception("API request timed out. Please check backend status.")
        except requests.exceptions.ConnectionError:
            raise Exception("Failed to connect to the backend API. Is FastAPI running on port 8000?")
        except Exception as e:
            raise Exception(f"API request failed: {str(e)}")

    @classmethod
    def login(cls, email: str, password: str) -> str:
        res = cls.request("POST", "auth/login", data={"email": email, "password": password})
        return res["access_token"]

    @classmethod
    def register(cls, email: str, password: str, full_name: str, role: str = "customer") -> Dict[str, Any]:
        return cls.request("POST", "auth/register", data={
            "email": email,
            "password": password,
            "full_name": full_name,
            "role": role
        })

    @classmethod
    def get_profile(cls) -> Dict[str, Any]:
        return cls.request("GET", "auth/profile")

    @classmethod
    def get_dashboard(
        cls, 
        household_id: Optional[str] = None, 
        start_date: Optional[str] = None, 
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        params = {}
        if household_id:
            params["household_id"] = household_id
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        return cls.request("GET", "dashboard", params=params)

    @classmethod
    def get_forecast(cls, horizon_days: int = 30) -> List[Dict[str, Any]]:
        return cls.request("GET", "forecast", params={"horizon_days": horizon_days}, timeout=60)

    @classmethod
    def get_weather_analysis(cls) -> Dict[str, Any]:
        return cls.request("GET", "weather-analysis")

    @classmethod
    def get_holiday_analysis(cls) -> Dict[str, Any]:
        return cls.request("GET", "holiday-analysis")

    @classmethod
    def get_anomalies(cls) -> List[Dict[str, Any]]:
        return cls.request("GET", "anomalies")

    @classmethod
    def get_clustering(cls) -> Dict[str, Any]:
        return cls.request("GET", "clustering", timeout=60)

    @classmethod
    def get_bill(cls, daily_usage: float, rate: float = 0.15, standing_charge: float = 0.24) -> Dict[str, Any]:
        return cls.request("GET", "bill", params={
            "daily_usage": daily_usage,
            "rate_per_kwh": rate,
            "standing_charge": standing_charge
        })

    @classmethod
    def get_carbon(cls, daily_usage: float) -> Dict[str, Any]:
        return cls.request("GET", "carbon", params={"daily_usage": daily_usage})

    @classmethod
    def get_recommendations(cls, temp_max: float, daily_usage: float) -> List[Dict[str, Any]]:
        return cls.request("GET", "recommendations", params={"temp_max": temp_max, "daily_usage": daily_usage})

    @classmethod
    def trigger_preprocess(cls, limit: Optional[int] = None) -> Dict[str, Any]:
        params = {}
        if limit:
            params["limit"] = limit
        return cls.request("POST", "preprocess", params=params)

    @classmethod
    def trigger_retraining(cls, limit: Optional[int] = None) -> Dict[str, Any]:
        params = {}
        if limit:
            params["limit"] = limit
        return cls.request("POST", "train", params=params, timeout=120)

    @classmethod
    def upload_dataset(cls, file_name: str, file_bytes: bytes) -> Dict[str, Any]:
        files = {"file": (file_name, file_bytes, "text/csv")}
        return cls.request("POST", "upload", files=files)

    @classmethod
    def get_model_history(cls) -> List[Dict[str, Any]]:
        return cls.request("GET", "history")

    @classmethod
    def upload_bill(cls, file_name: str, file_bytes: bytes) -> Dict[str, Any]:
        files = {"file": (file_name, file_bytes)}
        return cls.request("POST", "bill/upload", files=files)

    @classmethod
    def predict_uploaded_bill(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        return cls.request("POST", "bill/predict/upload", data=data)

    @classmethod
    def create_manual_bill(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        return cls.request("POST", "bill/manual", data=data)

    @classmethod
    def get_bill_history(cls) -> List[Dict[str, Any]]:
        return cls.request("GET", "bill/history")

    @classmethod
    def generate_bill_report(cls, prediction_id: int) -> Dict[str, Any]:
        return cls.request("POST", f"bill/report/{prediction_id}")

    @classmethod
    def download_bill_report(cls, prediction_id: int) -> bytes:
        url = f"{BASE_URL}/bill/report/download/{prediction_id}"
        headers = cls.get_headers()
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.content

    @classmethod
    def get_chat_history(cls) -> List[Dict[str, Any]]:
        return cls.request("GET", "chat/history")

    @classmethod
    def send_chat_message(cls, message: str) -> Dict[str, Any]:
        return cls.request("POST", "chat/message", data={"message": message})

    @classmethod
    def clear_chat_history(cls) -> Dict[str, Any]:
        return cls.request("DELETE", "chat/clear")

    @classmethod
    def get_households(cls) -> List[str]:
        return cls.request("GET", "households")
