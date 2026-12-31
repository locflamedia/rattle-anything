<?php

function answer(int $status, array $body): never
{
    http_response_code($status);
    header('content-type: application/json');
    echo json_encode($body);
    exit;
}

function number(mixed $text): ?int
{
    return is_string($text) && preg_match('/^[0-9]{1,9}$/D', $text) ? (int) $text : null;
}

$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$route = $_SERVER['REQUEST_METHOD'] . ' ' . $path;

if (preg_match('#^GET /price/([0-9]{1,9})$#D', $route, $match)) {
    $qty = number($_GET['qty'] ?? '1');
    if ($qty === null || $qty < 1 || $qty > 999) {
        answer(400, ['error' => 'bad qty']);
    }
    $cents = (int) $match[1];
    answer(200, ['cents' => $cents, 'qty' => $qty, 'total' => $cents * $qty]);
}

switch ($route) {
    case 'GET /health':
        answer(200, ['ok' => true]);

    case 'POST /discount':
        $body = json_decode(file_get_contents('php://input'), true);
        $total = $body['total'] ?? null;
        $percent = $body['percent'] ?? null;
        if (!is_int($total) || !is_int($percent) || $total < 0 || $total > 999999999 || $percent < 0 || $percent > 100) {
            answer(400, ['error' => 'bad discount']);
        }
        $off = intdiv($total * $percent, 100);
        answer(200, ['off' => $off, 'pay' => $total - $off]);

    case 'GET /shipping':
        $grams = number($_GET['grams'] ?? null);
        if ($grams === null) {
            answer(400, ['error' => 'bad grams']);
        }
        $fee = match (true) {
            $grams <= 500 => 1500,
            $grams <= 2000 => 3000,
            default => 3000 + 500 * (int) ceil(($grams - 2000) / 1000),
        };
        answer(200, ['grams' => $grams, 'fee' => $fee]);

    case 'GET /slug':
        $slug = preg_replace('/[^a-z0-9]+/', '-', strtolower($_GET['text'] ?? ''));
        answer(200, ['slug' => trim($slug, '-')]);

    case 'GET /now':
        answer(200, ['now' => time(), 'zone' => 'UTC']);
}

answer(404, ['error' => 'not found']);
