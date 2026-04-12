"use client";

import {
  createContext,
  useContext,
  useReducer,
  type Dispatch,
  type ReactNode,
} from "react";

export interface CaptureState {
  docType: "driver_license" | null;
  idFront: File | null;
  idBack: File | null;
  selfie: File | null;
  secondaryDoc: File | null;
  transactionState: string | null;
  notaryCommissionState: string | null;
  notaryCommissionExpires: string | null;
}

type CaptureAction =
  | { type: "SET_DOC_TYPE"; docType: "driver_license" }
  | { type: "SET_ID_FRONT"; file: File }
  | { type: "SET_ID_BACK"; file: File }
  | { type: "SET_SELFIE"; file: File }
  | { type: "SET_SECONDARY"; file: File }
  | { type: "CLEAR_ID_FRONT" }
  | { type: "CLEAR_ID_BACK" }
  | { type: "CLEAR_SELFIE" }
  | { type: "SET_TRANSACTION_STATE"; value: string }
  | { type: "SET_NOTARY_COMMISSION_STATE"; value: string }
  | { type: "SET_NOTARY_COMMISSION_EXPIRES"; value: string }
  | { type: "RESET" };

const initialState: CaptureState = {
  docType: null,
  idFront: null,
  idBack: null,
  selfie: null,
  secondaryDoc: null,
  transactionState: null,
  notaryCommissionState: null,
  notaryCommissionExpires: null,
};

function captureReducer(state: CaptureState, action: CaptureAction): CaptureState {
  switch (action.type) {
    case "SET_DOC_TYPE":
      return { ...state, docType: action.docType };
    case "SET_ID_FRONT":
      return { ...state, idFront: action.file };
    case "SET_ID_BACK":
      return { ...state, idBack: action.file };
    case "SET_SELFIE":
      return { ...state, selfie: action.file };
    case "SET_SECONDARY":
      return { ...state, secondaryDoc: action.file };
    case "CLEAR_ID_FRONT":
      return { ...state, idFront: null };
    case "CLEAR_ID_BACK":
      return { ...state, idBack: null };
    case "CLEAR_SELFIE":
      return { ...state, selfie: null };
    case "SET_TRANSACTION_STATE":
      return { ...state, transactionState: action.value };
    case "SET_NOTARY_COMMISSION_STATE":
      return { ...state, notaryCommissionState: action.value };
    case "SET_NOTARY_COMMISSION_EXPIRES":
      return { ...state, notaryCommissionExpires: action.value };
    case "RESET":
      return initialState;
  }
}

const CaptureContext = createContext<{
  state: CaptureState;
  dispatch: Dispatch<CaptureAction>;
} | null>(null);

export function CaptureProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(captureReducer, initialState);
  return (
    <CaptureContext.Provider value={{ state, dispatch }}>
      {children}
    </CaptureContext.Provider>
  );
}

export function useCapture() {
  const ctx = useContext(CaptureContext);
  if (!ctx) throw new Error("useCapture must be used within CaptureProvider");
  return ctx;
}
