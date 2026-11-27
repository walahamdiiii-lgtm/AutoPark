"""Apercu camera et detection ANPR a la demande."""

import queue
import threading
import tkinter as tk
import time
from tkinter import messagebox

import cv2
import customtkinter as ctk
from PIL import Image, ImageTk

from config import (
    COLOR_BACKGROUND,
    COLOR_CARD,
    COLOR_DANGER,
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_SUCCESS,
    COLOR_TEXT,
    CONFIDENCE_THRESHOLD,
    ENTRY_CAMERA,
    EXIT_CAMERA,
)
from database import (
    DatabaseError,
    ParkingFullError,
    VehicleNotParkedError,
    VehicleAlreadyParkedError,
    get_exit_quote,
    is_vehicle_active,
    get_payment_settings,
    register_vehicle_entry,
    register_vehicle_exit,
)
from modules.payment_dialog import choose_payment_method
from recognition.anpr import ANPRSystem
from recognition.camera_manager import CameraManager


class CamerasPage(ctk.CTkFrame):
    """Affiche le flux USB et lance YOLO + OCR sur demande."""

    AUTO_DETECTION_INTERVAL_MS = 2500
    PLATE_CONFIRMATION_WINDOW_SECONDS = 8
    REQUIRED_PLATE_CONFIRMATIONS = 2

    CAMERA_INDICES = {
        "Entrée": ENTRY_CAMERA,
        "Sortie": EXIT_CAMERA,
    }

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLOR_BACKGROUND)
        self.pack(fill="both", expand=True)

        self.camera_role = ctk.StringVar(master=self, value="Entrée")
        self.camera_manager = None
        self.anpr_system = None
        self.current_frame = None
        self.preview_image = None
        self.frame_job = None
        self.poll_job = None
        self.auto_detection_job = None
        self.detection_thread = None
        self.detection_results = queue.Queue()
        self.auto_entry_enabled = False
        self.plate_observations = {}
        self.last_recognized_plate = ""
        self.last_recognized_confidence = None

        self.create_interface()
        self.poll_job = self.after(100, self.poll_detection_results)
        self.start_camera()

    def create_interface(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=(20, 12))

        ctk.CTkLabel(
            header,
            text="Caméras et reconnaissance",
            font=("Arial", 26, "bold"),
            text_color=COLOR_TEXT,
        ).pack(side="left")

        self.camera_selector = ctk.CTkOptionMenu(
            header,
            values=list(self.CAMERA_INDICES),
            variable=self.camera_role,
            command=self.change_camera,
        )
        self.camera_selector.pack(side="right")

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=25, pady=(0, 10))

        self.start_button = ctk.CTkButton(
            controls,
            text="Démarrer",
            fg_color=COLOR_SUCCESS,
            command=self.start_camera,
        )
        self.start_button.pack(side="left", padx=(0, 8))

        self.stop_button = ctk.CTkButton(
            controls,
            text="Arrêter",
            fg_color=COLOR_DANGER,
            command=self.stop_camera,
        )
        self.stop_button.pack(side="left", padx=8)

        self.detect_button = ctk.CTkButton(
            controls,
            text="Détecter une plaque",
            fg_color=COLOR_PRIMARY,
            command=self.detect_current_frame,
            state="disabled",
        )
        self.detect_button.pack(side="left", padx=8)

        self.auto_entry_button = ctk.CTkButton(
            controls,
            text="Entrées auto : désactivées",
            fg_color=COLOR_CARD,
            command=self.toggle_auto_entry,
        )
        self.auto_entry_button.pack(side="left", padx=8)

        recording = ctk.CTkFrame(self, fg_color="transparent")
        recording.pack(fill="x", padx=25, pady=(0, 8))

        self.plate_input = ctk.CTkEntry(
            recording,
            placeholder_text="Matricule détecté ou à corriger",
            height=36,
        )
        self.plate_input.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.register_entry_button = ctk.CTkButton(
            recording,
            text="Enregistrer l'entrée",
            fg_color=COLOR_SUCCESS,
            command=self.register_camera_entry,
        )
        self.register_entry_button.pack(side="left", padx=4)

        self.register_exit_button = ctk.CTkButton(
            recording,
            text="Enregistrer la sortie",
            fg_color=COLOR_DANGER,
            command=self.register_camera_exit,
        )
        self.register_exit_button.pack(side="left", padx=(4, 0))

        self.status_label = ctk.CTkLabel(
            self,
            text="Initialisation de la caméra...",
            text_color=COLOR_SECONDARY,
            anchor="w",
        )
        self.status_label.pack(fill="x", padx=30, pady=(0, 8))

        self.preview_frame = ctk.CTkFrame(
            self,
            fg_color=COLOR_CARD,
            corner_radius=12,
        )
        self.preview_frame.pack(fill="both", expand=True, padx=25, pady=10)
        self.preview = tk.Label(
            self.preview_frame,
            text="Aucun flux vidéo",
            bg=COLOR_CARD,
            fg=COLOR_SECONDARY,
        )
        self.preview.pack(fill="both", expand=True, padx=4, pady=4)

        self.results_label = ctk.CTkLabel(
            self,
            text="Aucune détection lancée.",
            fg_color=COLOR_CARD,
            corner_radius=10,
            text_color=COLOR_TEXT,
            anchor="w",
            justify="left",
        )
        self.results_label.pack(fill="x", padx=25, pady=(0, 20))

    def start_camera(self):
        if self.camera_manager is not None:
            return

        role = self.camera_role.get()
        camera_index = self.CAMERA_INDICES[role]
        try:
            self.camera_manager = CameraManager(camera_index)
        except (RuntimeError, cv2.error) as error:
            self.status_label.configure(
                text=f"Caméra {role.lower()} indisponible : {error}",
                text_color=COLOR_DANGER,
            )
            return

        self.status_label.configure(
            text=self.camera_status_text(role, camera_index),
            text_color=COLOR_SUCCESS,
        )
        self.auto_entry_button.configure(
            state="normal" if role == "Entrée" else "disabled"
        )
        self.detect_button.configure(state="normal")
        self.read_next_frame()
        self.schedule_auto_detection()

    def camera_status_text(self, role, camera_index):
        text = f"Caméra {role.lower()} active (index {camera_index})."
        if role == "Entrée" and self.auto_entry_enabled:
            return f"{text} Enregistrement automatique activé."
        if role == "Sortie":
            return f"{text} Les sorties restent manuelles."
        return text

    def stop_camera(self):
        if self.frame_job is not None:
            self.after_cancel(self.frame_job)
            self.frame_job = None
        if self.auto_detection_job is not None:
            self.after_cancel(self.auto_detection_job)
            self.auto_detection_job = None

        if self.camera_manager is not None:
            self.camera_manager.release()
            self.camera_manager = None

        self.current_frame = None
        self.preview_image = None
        self.preview.configure(image="", text="Aperçu arrêté")
        self.detect_button.configure(state="disabled")
        self.status_label.configure(
            text="Caméra arrêtée.",
            text_color=COLOR_SECONDARY,
        )

    def toggle_auto_entry(self):
        if self.camera_role.get() != "Entrée":
            return

        self.auto_entry_enabled = not self.auto_entry_enabled
        self.plate_observations.clear()
        self.auto_entry_button.configure(
            text=(
                "Entrées auto : activées"
                if self.auto_entry_enabled
                else "Entrées auto : désactivées"
            ),
            fg_color=(
                COLOR_SUCCESS if self.auto_entry_enabled else COLOR_CARD
            ),
        )

        if self.auto_entry_enabled:
            self.schedule_auto_detection()
            self.status_label.configure(
                text="Enregistrement automatique des entrées activé.",
                text_color=COLOR_SUCCESS,
            )
        else:
            if self.auto_detection_job is not None:
                self.after_cancel(self.auto_detection_job)
                self.auto_detection_job = None
            self.status_label.configure(
                text="Enregistrement automatique des entrées désactivé.",
                text_color=COLOR_SECONDARY,
            )

    def schedule_auto_detection(self):
        if (
            self.auto_entry_enabled
            and self.camera_role.get() == "Entrée"
            and self.camera_manager is not None
            and self.auto_detection_job is None
        ):
            self.auto_detection_job = self.after(
                self.AUTO_DETECTION_INTERVAL_MS,
                self.detect_entry_automatically,
            )

    def detect_entry_automatically(self):
        self.auto_detection_job = None
        if (
            not self.auto_entry_enabled
            or self.camera_role.get() != "Entrée"
            or self.camera_manager is None
        ):
            return

        if self.current_frame is not None and (
            self.detection_thread is None
            or not self.detection_thread.is_alive()
        ):
            self.start_detection(self.current_frame.copy(), automatic=True)

        self.schedule_auto_detection()

    def change_camera(self, selected_role):
        if selected_role not in self.CAMERA_INDICES:
            return
        self.camera_role.set(selected_role)
        self.stop_camera()
        self.start_camera()

    def read_next_frame(self):
        if self.camera_manager is None:
            return

        try:
            frame = self.camera_manager.read_frame()
        except (RuntimeError, cv2.error) as error:
            self.stop_camera()
            self.status_label.configure(
                text=f"Erreur de lecture caméra : {error}",
                text_color=COLOR_DANGER,
            )
            return

        self.current_frame = frame
        self.display_frame(frame)
        self.frame_job = self.after(30, self.read_next_frame)

    def display_frame(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb_frame)
        image.thumbnail((900, 470))

        self.preview_image = ImageTk.PhotoImage(image, master=self.preview)
        self.preview.configure(image=self.preview_image, text="")

    def detect_current_frame(self):
        if self.current_frame is None:
            self.status_label.configure(
                text="Aucune image disponible pour la détection.",
                text_color=COLOR_DANGER,
            )
            return

        self.start_detection(self.current_frame.copy(), automatic=False)

    def start_detection(self, frame, automatic):
        if self.detection_thread is not None and self.detection_thread.is_alive():
            return

        self.detect_button.configure(state="disabled")
        self.status_label.configure(
            text=(
                "Vérification automatique d'une entrée..."
                if automatic
                else "Détection YOLO et lecture OCR en cours..."
            ),
            text_color=COLOR_PRIMARY,
        )
        if not automatic:
            self.results_label.configure(text="Analyse de l'image...")
        self.detection_thread = threading.Thread(
            target=self.run_detection,
            args=(frame, automatic),
            daemon=True,
        )
        self.detection_thread.start()

    def run_detection(self, frame, automatic=False):
        try:
            if self.anpr_system is None:
                self.anpr_system = ANPRSystem()
            results = self.anpr_system.process_image(frame)
        except (ImportError, OSError, RuntimeError, ValueError, cv2.error) as error:
            self.detection_results.put(("error", (str(error), automatic)))
        else:
            self.detection_results.put(
                ("success", (frame, results, automatic))
            )

    def poll_detection_results(self):
        if not self.winfo_exists():
            return

        try:
            outcome, payload = self.detection_results.get_nowait()
        except queue.Empty:
            if (
                self.detection_thread is not None
                and not self.detection_thread.is_alive()
            ):
                self.detection_thread = None
                self.detect_button.configure(state="normal")
                self.status_label.configure(
                    text="La détection a échoué. Consultez la console.",
                    text_color=COLOR_DANGER,
                )
        else:
            self.detection_thread = None
            self.detect_button.configure(state="normal")
            if outcome == "error":
                error_message, automatic = payload
                self.status_label.configure(
                    text=(
                        f"Erreur d'entrée automatique : {error_message}"
                        if automatic
                        else f"Erreur de détection : {error_message}"
                    ),
                    text_color=COLOR_DANGER,
                )
            else:
                frame, results, automatic = payload
                self.show_detection_results(frame, results, automatic)
                if automatic:
                    self.register_auto_entries(results)

        self.poll_job = self.after(100, self.poll_detection_results)

    def register_auto_entries(self, results):
        if not self.auto_entry_enabled or self.camera_role.get() != "Entrée":
            return

        now = time.monotonic()
        self.plate_observations = {
            plate: observation
            for plate, observation in self.plate_observations.items()
            if now - observation[1] <= self.PLATE_CONFIRMATION_WINDOW_SECONDS
        }
        seen_in_scan = set()

        for result in results:
            plate = result["plate"].strip().upper()
            if (
                not result["success"]
                or not plate
                or result["ocr_confidence"] < CONFIDENCE_THRESHOLD
                or plate in seen_in_scan
            ):
                continue
            seen_in_scan.add(plate)

            try:
                if is_vehicle_active(plate):
                    self.plate_observations.pop(plate, None)
                    continue
            except DatabaseError as error:
                self.status_label.configure(
                    text=f"Erreur de base de données : {error}",
                    text_color=COLOR_DANGER,
                )
                return

            previous = self.plate_observations.get(plate)
            if (
                previous is not None
                and now - previous[1] <= self.PLATE_CONFIRMATION_WINDOW_SECONDS
            ):
                confirmations = previous[0] + 1
            else:
                confirmations = 1
            self.plate_observations[plate] = (confirmations, now)

            if confirmations < self.REQUIRED_PLATE_CONFIRMATIONS:
                self.status_label.configure(
                    text=(
                        f"Confirmation de la plaque {plate} "
                        f"({confirmations}/{self.REQUIRED_PLATE_CONFIRMATIONS})."
                    ),
                    text_color=COLOR_PRIMARY,
                )
                continue

            try:
                entry = register_vehicle_entry(
                    plate,
                    vehicle_type="Voiture",
                    camera_type=f"Index {self.CAMERA_INDICES['Entrée']}",
                    confidence=result["ocr_confidence"],
                    event_type="ENTREE_AUTOMATIQUE",
                )
            except VehicleAlreadyParkedError:
                self.plate_observations.pop(plate, None)
                continue
            except ParkingFullError as error:
                self.plate_observations.pop(plate, None)
                self.status_label.configure(
                    text=str(error),
                    text_color=COLOR_DANGER,
                )
                continue
            except (DatabaseError, RuntimeError, ValueError) as error:
                self.plate_observations.pop(plate, None)
                self.status_label.configure(
                    text=f"Entrée automatique impossible : {error}",
                    text_color=COLOR_DANGER,
                )
                continue

            self.plate_observations.pop(plate, None)
            self.status_label.configure(
                text=(
                    f"Entrée enregistrée automatiquement : {plate}, "
                    f"place {entry['space_code']}."
                ),
                text_color=COLOR_SUCCESS,
            )
            self.results_label.configure(
                text=(
                    f"Entrée enregistrée : {plate}\n"
                    f"Place : {entry['space_code']}\n"
                    f"Confiance OCR : {result['ocr_confidence']:.0%}"
                )
            )

    def show_detection_results(self, frame, results, automatic=False):
        if not results:
            if not automatic:
                self.last_recognized_plate = ""
                self.last_recognized_confidence = None
            self.status_label.configure(
                text="Aucune plaque détectée dans cette image.",
                text_color=COLOR_SECONDARY,
            )
            self.results_label.configure(text="Aucune plaque détectée.")
            return

        candidates = [
            result
            for result in results
            if result["success"]
            and result["plate"].strip()
            and result["ocr_confidence"] >= CONFIDENCE_THRESHOLD
        ]
        if not automatic:
            candidate = max(
                candidates,
                key=lambda result: result["ocr_confidence"],
                default=None,
            )
            if candidate is not None:
                self.last_recognized_plate = candidate["plate"].strip().upper()
                self.last_recognized_confidence = candidate["ocr_confidence"]
                self.plate_input.delete(0, "end")
                self.plate_input.insert(0, self.last_recognized_plate)
            else:
                self.last_recognized_plate = ""
                self.last_recognized_confidence = None

        lines = []
        for index, result in enumerate(results, start=1):
            x1, y1, x2, y2 = result["bbox"]
            cv2.rectangle(frame, (x1, y1), (x2, y2), (34, 197, 94), 2)
            if result["plate"]:
                cv2.putText(
                    frame,
                    result["plate"],
                    (x1, max(25, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (34, 197, 94),
                    2,
                )
            lines.append(
                f"{index}. {result['plate'] or 'Texte illisible'}"
                f" | OCR {result['ocr_confidence']:.0%}"
                f" | YOLO {result['detection_confidence']:.0%}"
            )

        self.display_frame(frame)
        self.status_label.configure(
            text=f"{len(results)} plaque(s) détectée(s).",
            text_color=COLOR_SUCCESS,
        )
        self.results_label.configure(text="\n".join(lines))

    def clear_recording_plate(self):
        self.plate_input.delete(0, "end")
        self.last_recognized_plate = ""
        self.last_recognized_confidence = None

    def get_recording_plate(self):
        plate = self.plate_input.get().strip().upper()
        if not plate:
            messagebox.showwarning(
                "Matricule manquant",
                "Détectez une plaque ou saisissez son matricule.",
                parent=self.winfo_toplevel(),
            )
            return None

        confidence = (
            self.last_recognized_confidence
            if plate == self.last_recognized_plate
            else None
        )
        return plate, confidence

    def register_camera_entry(self):
        selected = self.get_recording_plate()
        if selected is None:
            return
        plate, confidence = selected
        confidence_text = (
            f"Confiance OCR : {confidence:.0%}"
            if confidence is not None
            else "Matricule saisi ou corrigé manuellement"
        )
        if not messagebox.askyesno(
            "Confirmer l'entrée",
            f"Enregistrer l'entrée du véhicule {plate} ?\n"
            f"{confidence_text}",
            parent=self.winfo_toplevel(),
        ):
            return

        try:
            entry = register_vehicle_entry(
                plate,
                camera_type=f"Index {self.CAMERA_INDICES[self.camera_role.get()]}",
                confidence=confidence if confidence is not None else 0.0,
                event_type="ENTREE_CAMERA",
            )
        except VehicleAlreadyParkedError as error:
            messagebox.showwarning(
                "Véhicule déjà présent",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return
        except ParkingFullError as error:
            messagebox.showwarning(
                "Parking complet",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return
        except ValueError as error:
            messagebox.showwarning(
                "Entrée impossible",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return
        except (DatabaseError, RuntimeError) as error:
            messagebox.showerror(
                "Erreur",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return

        self.clear_recording_plate()
        self.status_label.configure(
            text=(
                f"Entrée enregistrée : {entry['plate_number']}, "
                f"place {entry['space_code']}."
            ),
            text_color=COLOR_SUCCESS,
        )
        messagebox.showinfo(
            "Entrée enregistrée",
            f"Matricule : {entry['plate_number']}\n"
            f"Emplacement : {entry['space_code']}\n"
            f"Heure : {entry['entry_time']}",
            parent=self.winfo_toplevel(),
        )

    def register_camera_exit(self):
        selected = self.get_recording_plate()
        if selected is None:
            return
        plate, confidence = selected

        try:
            quote = get_exit_quote(plate)
            payment_methods = get_payment_settings()["payment_methods"]
        except VehicleNotParkedError as error:
            messagebox.showwarning(
                "Introuvable",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return
        except (DatabaseError, RuntimeError, ValueError) as error:
            messagebox.showerror(
                "Erreur",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return

        hours = quote["duration_minutes"] // 60
        minutes = quote["duration_minutes"] % 60
        confidence_text = (
            f"\nConfiance OCR : {confidence:.0%}"
            if confidence is not None
            else "\nMatricule saisi ou corrigé manuellement"
        )
        payment_method = choose_payment_method(
            self,
            payment_methods,
            "Confirmer la sortie",
            f"Matricule : {quote['plate_number']}\n"
            f"Place : {quote['space_code']}\n"
            f"Durée : {hours}h {minutes}min\n"
            f"Montant : {quote['amount']:.2f} DT\n"
            f"{confidence_text}",
        )
        if payment_method is None:
            return

        try:
            result = register_vehicle_exit(
                plate,
                payment_method=payment_method,
                camera_type=f"Index {self.CAMERA_INDICES[self.camera_role.get()]}",
                confidence=confidence if confidence is not None else 0.0,
                event_type="SORTIE_CAMERA",
                exit_time=quote["exit_time"],
            )
        except VehicleNotParkedError as error:
            messagebox.showwarning(
                "Introuvable",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return
        except (DatabaseError, RuntimeError, ValueError) as error:
            messagebox.showerror(
                "Erreur",
                str(error),
                parent=self.winfo_toplevel(),
            )
            return

        self.clear_recording_plate()
        hours = result["duration_minutes"] // 60
        minutes = result["duration_minutes"] % 60
        self.status_label.configure(
            text=(
                f"Sortie enregistrée : {result['plate_number']} "
                f"({result['amount']:.2f} DT)."
            ),
            text_color=COLOR_SUCCESS,
        )
        messagebox.showinfo(
            "Sortie enregistrée",
            f"Véhicule : {result['plate_number']}\n"
            f"Durée : {hours}h {minutes}min\n"
            f"Payé : {result['amount']:.2f} DT\n"
            "La place est maintenant libre.",
            parent=self.winfo_toplevel(),
        )

    def destroy(self):
        if self.frame_job is not None:
            self.after_cancel(self.frame_job)
            self.frame_job = None
        if self.auto_detection_job is not None:
            self.after_cancel(self.auto_detection_job)
            self.auto_detection_job = None
        if self.poll_job is not None:
            self.after_cancel(self.poll_job)
            self.poll_job = None
        if self.camera_manager is not None:
            self.camera_manager.release()
            self.camera_manager = None
        super().destroy()
