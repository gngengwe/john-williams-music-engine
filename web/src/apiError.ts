export class ApiError extends Error {
  constructor(public status: number, public field: string, message: string) {
    super(message);
  }
}
