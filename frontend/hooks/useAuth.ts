export function useAuth(){return {accessToken:typeof window!=="undefined"?localStorage.getItem("access_token"):null}}
