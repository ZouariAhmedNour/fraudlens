resource "aws_s3_bucket" "raw" {
  bucket = "raw"
}

resource "aws_s3_bucket" "artifacts" {
  bucket = "artifacts"
}
